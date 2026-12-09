#!/usr/bin/env python3
"""pac2vni - Decrypt Pin2DMD PAC colorization files into PAL + VNI/FSQ files.

Faithful reimplementation of freezy/dmd-extensions' PAC loader
(LibDmd/Converter/Vni/VniLoader.cs):

  * header "PAC " + version byte (v1 and v2 supported)
  * chunks: int16 BE type (1 = PAL, 2 = animation), int32 BE length, data
  * PAC v2: every 32-bit word is bit-reversed (its own inverse)
  * AES-128-CBC with key = IV (as in dmdext: aes.Key = aes.IV = vni.key)
  * chunk payload is gzip-compressed after decryption
  * animation chunk: "VPIN" header -> VNI ; otherwise FSQ when the palette
    is v1 or the chunk starts with "FSQ " (same rule as dmdext LoadPacFsq)

The extracted bytes are exactly what dmdext feeds to its PAL/VNI parsers,
i.e. identical to standalone .pal / .vni / .fsq files.

Usage:
    python3 pac2vni.py mygame.pac                  # key from pac2vni.ini
    python3 pac2vni.py mygame.pac --key ***        # or env VNI_KEY
    python3 pac2vni.py mygame.pac -o salida
    python3 pac2vni.py --selftest

Key resolution order: --key flag, then VNI_KEY environment variable, then a
config file (same idea as dmdext's DmdDevice.ini). The config file is looked
for at pac2vni.ini next to this script, then pac2vni.ini in the current
folder (or an explicit path with --config). Format:

    vni.key = *** hex chars>

Keep the config file private: it stores the key in plain text, so never
commit or share it.

Output names default to pin2dmd.pal / pin2dmd.vni (the Pin2DMD spec names
that VPX's VNI plugin expects); override with --name if ever needed.

Decryption keys are distributed by the community; see the README for sources.
No third-party dependencies: pure Python 3.8+.
"""

import argparse
import configparser
import os
import re
import sys
import zlib

# --------------------------------------------------------------------------
# GF(2^8) arithmetic and AES S-box (generated, not hardcoded)
# --------------------------------------------------------------------------

def _gmul(x, y):
    r = 0
    while y:
        if y & 1:
            r ^= x
        hi = x & 0x80
        x = (x << 1) & 0xFF
        if hi:
            x ^= 0x1B
        y >>= 1
    return r


def _build_tables():
    # log/exp tables with generator 3
    log = [0] * 256
    exp = [0] * 512
    p = 1
    for i in range(255):
        exp[i] = p
        log[p] = i
        p = _gmul(p, 3)
    for i in range(255, 512):
        exp[i] = exp[i - 255]

    def ginv(x):
        return 0 if x == 0 else exp[255 - log[x]]

    def rotl8(v, n):
        return ((v << n) | (v >> (8 - n))) & 0xFF

    sbox = [0] * 256
    for x in range(256):
        b = ginv(x)
        sbox[x] = b ^ rotl8(b, 1) ^ rotl8(b, 2) ^ rotl8(b, 3) ^ rotl8(b, 4) ^ 0x63

    inv_sbox = [0] * 256
    for x in range(256):
        inv_sbox[sbox[x]] = x

    rcon = [0] * 11
    r = 1
    for i in range(1, 11):
        rcon[i] = r
        r = _gmul(r, 2)

    t2 = [_gmul(x, 2) for x in range(256)]
    t3 = [_gmul(x, 3) for x in range(256)]
    t9 = [_gmul(x, 9) for x in range(256)]
    t11 = [_gmul(x, 11) for x in range(256)]
    t13 = [_gmul(x, 13) for x in range(256)]
    t14 = [_gmul(x, 14) for x in range(256)]

    rbit = [int(format(i, "08b")[::-1], 2) for i in range(256)]
    return sbox, inv_sbox, rcon, t2, t3, t9, t11, t13, t14, rbit


SBOX, INV_SBOX, RCON, T2, T3, T9, T11, T13, T14, RBIT = _build_tables()

# --------------------------------------------------------------------------
# AES-128 (encrypt + decrypt, needed for round-trip self-tests)
# --------------------------------------------------------------------------

def _expand_key(key):
    assert len(key) == 16, "AES-128 key must be 16 bytes"
    w = [int.from_bytes(key[4 * i:4 * i + 4], "big") for i in range(4)]
    rcon_i = 1
    for i in range(4, 44):
        t = w[i - 1]
        if i % 4 == 0:
            t = ((t << 8) | (t >> 24)) & 0xFFFFFFFF  # RotWord
            t = (SBOX[(t >> 24) & 0xFF] << 24) | (SBOX[(t >> 16) & 0xFF] << 16) \
                | (SBOX[(t >> 8) & 0xFF] << 8) | SBOX[t & 0xFF]
            t ^= RCON[rcon_i] << 24
            rcon_i += 1
        w.append(w[i - 4] ^ t)
    return w


def _add_round_key(s, w, rnd):
    for c in range(4):
        word = w[4 * rnd + c]
        s[0 + 4 * c] ^= (word >> 24) & 0xFF
        s[1 + 4 * c] ^= (word >> 16) & 0xFF
        s[2 + 4 * c] ^= (word >> 8) & 0xFF
        s[3 + 4 * c] ^= word & 0xFF


def _encrypt_block(s, w):
    _add_round_key(s, w, 0)
    for rnd in range(1, 10):
        for i in range(16):
            s[i] = SBOX[s[i]]
        # ShiftRows
        s = bytearray([s[0], s[5], s[10], s[15],
                       s[4], s[9], s[14], s[3],
                       s[8], s[13], s[2], s[7],
                       s[12], s[1], s[6], s[11]])
        # MixColumns
        for c in range(4):
            a0, a1, a2, a3 = s[4 * c], s[4 * c + 1], s[4 * c + 2], s[4 * c + 3]
            s[4 * c] = T2[a0] ^ T3[a1] ^ a2 ^ a3
            s[4 * c + 1] = a0 ^ T2[a1] ^ T3[a2] ^ a3
            s[4 * c + 2] = a0 ^ a1 ^ T2[a2] ^ T3[a3]
            s[4 * c + 3] = T3[a0] ^ a1 ^ a2 ^ T2[a3]
        _add_round_key(s, w, rnd)
    for i in range(16):
        s[i] = SBOX[s[i]]
    s = bytearray([s[0], s[5], s[10], s[15],
                   s[4], s[9], s[14], s[3],
                   s[8], s[13], s[2], s[7],
                   s[12], s[1], s[6], s[11]])
    _add_round_key(s, w, 10)
    return s


def _decrypt_block(s, w):
    _add_round_key(s, w, 10)
    for rnd in range(9, 0, -1):
        # InvShiftRows
        s = bytearray([s[0], s[13], s[10], s[7],
                       s[4], s[1], s[14], s[11],
                       s[8], s[5], s[2], s[15],
                       s[12], s[9], s[6], s[3]])
        for i in range(16):
            s[i] = INV_SBOX[s[i]]
        _add_round_key(s, w, rnd)
        # InvMixColumns
        for c in range(4):
            a0, a1, a2, a3 = s[4 * c], s[4 * c + 1], s[4 * c + 2], s[4 * c + 3]
            s[4 * c] = T14[a0] ^ T11[a1] ^ T13[a2] ^ T9[a3]
            s[4 * c + 1] = T9[a0] ^ T14[a1] ^ T11[a2] ^ T13[a3]
            s[4 * c + 2] = T13[a0] ^ T9[a1] ^ T14[a2] ^ T11[a3]
            s[4 * c + 3] = T11[a0] ^ T13[a1] ^ T9[a2] ^ T14[a3]
    # InvShiftRows
    s = bytearray([s[0], s[13], s[10], s[7],
                   s[4], s[1], s[14], s[11],
                   s[8], s[5], s[2], s[15],
                   s[12], s[9], s[6], s[3]])
    for i in range(16):
        s[i] = INV_SBOX[s[i]]
    _add_round_key(s, w, 0)
    return s


def _xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def cbc_decrypt(data, key, iv):
    if len(data) % 16 != 0:
        raise ValueError("CBC input length must be a multiple of 16 bytes")
    w = _expand_key(key)
    out = bytearray()
    cprev = iv
    for i in range(0, len(data), 16):
        block = _decrypt_block(bytearray(data[i:i + 16]), w)
        out += _xor(block, cprev)
        cprev = data[i:i + 16]
    return bytes(out)


def cbc_encrypt(data, key, iv):
    """Only used by the self-test packer (inverse of cbc_decrypt)."""
    if len(data) % 16 != 0:
        raise ValueError("CBC input length must be a multiple of 16 bytes")
    w = _expand_key(key)
    out = bytearray()
    pprev = iv
    for i in range(0, len(data), 16):
        x = _encrypt_block(bytearray(_xor(data[i:i + 16], pprev)), w)
        out += x
        pprev = x
    return bytes(out)


# --------------------------------------------------------------------------
# PAC parsing (mirrors VniLoader.cs)
# --------------------------------------------------------------------------

def _pac_v2_decode(data):
    """PAC v2 reverses all 32 bits in every four-byte word (self-inverse)."""
    if len(data) % 4 != 0:
        raise ValueError("PAC v2 encrypted chunk length must be a multiple of 4")
    out = bytearray(len(data))
    for i in range(0, len(data), 4):
        out[i] = RBIT[data[i + 3]]
        out[i + 1] = RBIT[data[i + 2]]
        out[i + 2] = RBIT[data[i + 1]]
        out[i + 3] = RBIT[data[i]]
    return bytes(out)


def _gunzip(data):
    d = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        return d.decompress(data) + d.flush()
    except zlib.error as e:
        raise ValueError(
            "chunk is not valid gzip after decryption - wrong vni.key?"
        ) from e


def parse_pac(data, key):
    """Returns (version, pal_bytes_or_None, anim_bytes_or_None)."""
    if data[:4] != b"PAC ":
        raise ValueError("not a valid PAC file (missing 'PAC ' header)")
    version = data[4]
    if version > 2:
        raise ValueError("PAC v%d is not supported (max v2)" % version)
    pos = 5
    pal = None
    anim = None
    while pos < len(data):
        if pos + 6 > len(data):
            raise ValueError("truncated PAC chunk header")
        ctype = int.from_bytes(data[pos:pos + 2], "big")
        clen = int.from_bytes(data[pos + 2:pos + 6], "big")
        pos += 6
        if pos + clen > len(data):
            raise ValueError("truncated PAC chunk data")
        cdata = data[pos:pos + clen]
        pos += clen
        if version == 2:
            cdata = _pac_v2_decode(cdata)
        plain = _gunzip(cbc_decrypt(cdata, key, key))
        if ctype == 1:  # Pal
            if pal is not None:
                print("warning: multiple PAL chunks, keeping the last one")
            pal = plain
        elif ctype == 2:  # Vni/FSQ
            if anim is not None:
                print("warning: multiple animation chunks, keeping the last one")
            anim = plain
        else:
            print("warning: unknown chunk type %d, skipped" % ctype)
    return version, pal, anim


def default_base_name(filename):
    # Pin2DMD spec: the VNI plugin looks for fixed names pin2dmd.pal/pin2dmd.vni
    return "pin2dmd"


# --------------------------------------------------------------------------
# Config file (DmdDevice.ini-style: a plain 'vni.key = <hex>' line)
# --------------------------------------------------------------------------

def find_config(explicit=None):
    """Return the path of the config file to use, or None."""
    if explicit:
        return explicit if os.path.isfile(explicit) else None
    candidates = (
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "pac2vni.ini"),
        os.path.join(os.getcwd(), "pac2vni.ini"),
    )
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def read_key_from_config(path):
    """Read vni.key (or key) from a DmdDevice.ini-style config. Returns str|None."""
    cp = configparser.ConfigParser(interpolation=None)
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    if not text.lstrip().startswith("["):
        text = "[vni]\n" + text  # allow a flat file without a section header
    cp.read_string(text)
    for section in cp.sections():
        for opt in ("vni.key", "key"):
            if cp.has_option(section, opt):
                value = cp.get(section, opt).strip()
                if value:
                    return value
    return None


def main():
    ap = argparse.ArgumentParser(
        description="Decrypt a Pin2DMD PAC colorization into .pal + .vni/.fsq files.")
    ap.add_argument("pac", nargs="?", help="path to the .pac file")
    ap.add_argument("--key", help="vni.key in hex (32 chars); overrides VNI_KEY and the config file")
    ap.add_argument("--config", help="path to a config file holding 'vni.key = <hex>' "
                                     "(default: pac2vni.ini next to this script)")
    ap.add_argument("-o", "--outdir", help="output directory (default: next to the PAC)")
    ap.add_argument("--name", help="base name for the outputs (default: pin2dmd, per Pin2DMD spec)")
    ap.add_argument("--selftest", action="store_true", help="run built-in tests and exit")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    if not args.pac:
        ap.error("missing PAC file (or use --selftest)")

    cfg_key = None
    cfg_path = find_config(args.config)
    if args.config and not cfg_path:
        ap.error("config file not found: %s" % args.config)
    if cfg_path:
        try:
            cfg_key = read_key_from_config(cfg_path)
        except (OSError, configparser.Error) as e:
            sys.exit("error: could not read config %s: %s" % (cfg_path, e))
        if cfg_key:
            print("key loaded from config: %s" % cfg_path)

    key_hex = (args.key or os.environ.get("VNI_KEY") or cfg_key or "").strip()
    if not key_hex:
        ap.error("no key: pass --key <hex>, set env VNI_KEY, or put "
                 "'vni.key = <hex>' in pac2vni.ini (next to the script)")
    if len(key_hex) % 2 != 0:
        sys.exit("error: the key cannot have an odd number of hex digits")
    try:
        key = bytes.fromhex(key_hex)
    except ValueError:
        if cfg_key and cfg_path:
            sys.exit("error: key is not valid hex. Did you replace the placeholder "
                     "key in %s with the real 32 hex-character PAC key?" % cfg_path)
        sys.exit("error: key is not valid hex")
    if len(key) != 16:
        sys.exit("error: vni.key must be 16 bytes (32 hex chars), got %d" % len(key))

    with open(args.pac, "rb") as f:
        data = f.read()

    version, pal, anim = parse_pac(data, key)
    print("PAC v%d read OK" % version)

    if pal is None and anim is None:
        sys.exit("error: PAC contains no usable chunks")

    outdir = args.outdir or os.path.dirname(os.path.abspath(args.pac))
    os.makedirs(outdir, exist_ok=True)
    base = args.name or default_base_name(args.pac)

    written = []
    if pal is not None:
        pal_ver = pal[0] if pal else None
        path = os.path.join(outdir, base + ".pal")
        with open(path, "wb") as f:
            f.write(pal)
        written.append(path)
        print("PAL v%s written: %s (%d bytes)" % (pal_ver, path, len(pal)))
    else:
        pal_ver = None

    if anim is not None:
        # same rule as dmdext LoadPacFsq: FSQ only when a palette exists and
        # the chunk says "FSQ " or the palette is v1
        if pal is not None and (anim.startswith(b"FSQ ") or pal_ver == 1):
            ext = "fsq"
        else:
            ext = "vni"
        path = os.path.join(outdir, base + "." + ext)
        with open(path, "wb") as f:
            f.write(anim)
        written.append(path)
        print("%s written: %s (%d bytes)" % (ext.upper(), path, len(anim)))
        if ext == "fsq":
            print("note: this is an FSQ animation (PAL v1 style). VPX's VNI plugin "
                  "expects PAL+VNI; if it does not load, tell me and we'll look closer.")
    else:
        print("note: PAC has no animation chunk (palette only)")

    print("\nDone. Put the files where VPX 10.9's VNI plugin looks for them:")
    print("  <table folder>\\vni\\%s.pal + %s.vni   (new per-table layout)" % (base, base))
    print("  or the folder set in the plugin's 'VNI Folder' setting.")
    print("Names follow the Pin2DMD spec (pin2dmd.pal/pin2dmd.vni).")
    return 0


# --------------------------------------------------------------------------
# Self-tests
# --------------------------------------------------------------------------

def selftest():
    import random

    ok = True

    def check(name, cond):
        nonlocal ok
        print(("PASS" if cond else "FAIL") + "  " + name)
        ok = ok and cond

    # 1. S-box sanity (known AES values)
    check("sbox[0x00] == 0x63", SBOX[0x00] == 0x63)
    check("sbox[0x53] == 0xed", SBOX[0x53] == 0xed)
    check("inv_sbox inverts sbox", all(INV_SBOX[SBOX[x]] == x for x in range(256)))

    # 2. AES-128 ECB vector (verified against OpenSSL enc -aes-128-ecb)
    key = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
    ct = bytes.fromhex("3925841d02dc09fbdc118597196a0b32")
    pt_expected = bytes.fromhex("3243f6a8885a308d313198a2e0370734")
    w = _expand_key(key)
    check("AES-128-ECB block (OpenSSL-verified)", bytes(_decrypt_block(bytearray(ct), w)) == pt_expected)

    # 3. SP 800-38A F.2.1 CBC-AES128 vector (first block)
    iv = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
    ct_cbc = bytes.fromhex("7649abac8119b246cee98e9b12e9197d")
    pt_cbc = bytes.fromhex("6bc1bee22e409f96e93d7e117393172a")
    check("SP800-38A AES-128-CBC block", cbc_decrypt(ct_cbc, key, iv) == pt_cbc)

    # 4. Round-trip: pack a synthetic PAC (v1 and v2) and parse it back
    rng = random.Random(42)
    test_key = bytes.fromhex("00112233445566778899aabbccddeeff")  # dummy test key
    fake_pal = bytes([2]) + bytes(rng.randrange(256) for _ in range(300))
    fake_vni = b"VPIN" + bytes(rng.randrange(256) for _ in range(500))

    def pack(version):
        chunks = b""
        for ctype, raw in ((1, fake_pal), (2, fake_vni)):
            # gzip format container
            co = zlib.compressobj(9, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
            comp = co.compress(raw) + co.flush()
            if len(comp) % 16:
                comp += b"\x00" * (16 - len(comp) % 16)  # zero padding
            enc = cbc_encrypt(comp, test_key, test_key)
            if version == 2:
                enc = _pac_v2_decode(enc)  # self-inverse
            chunks += ctype.to_bytes(2, "big") + len(enc).to_bytes(4, "big") + enc
        return b"PAC " + bytes([version]) + chunks

    for version in (1, 2):
        pac = pack(version)
        v, pal, anim = parse_pac(pac, test_key)
        check("round-trip PAC v%d version" % version, v == version)
        check("round-trip PAC v%d PAL" % version, pal == fake_pal)
        check("round-trip PAC v%d VNI" % version, anim == fake_vni)

    # 5. wrong key must fail loudly, not silently
    try:
        parse_pac(pack(1), bytes(16))
        check("wrong key raises", False)
    except (ValueError, zlib.error):
        check("wrong key raises", True)

    # 6. config file parsing (DmdDevice.ini style)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "section.ini")
        with open(p, "w") as f:
            f.write("# comment line\nvni.key = abcdef0123456789abcdef0123456789\n")
        check("config: vni.key parsed", read_key_from_config(p) == "abcdef0123456789abcdef0123456789")
        p2 = os.path.join(td, "flat.ini")
        with open(p2, "w") as f:
            f.write("vni.key = 00112233445566778899aabbccddeeff\n")
        check("config: flat file without section", read_key_from_config(p2) == "00112233445566778899aabbccddeeff")
        p3 = os.path.join(td, "other.ini")
        with open(p3, "w") as f:
            f.write("[VNI]\nkey = ffffffffffffffffffffffffffffffff\n")
        check("config: [VNI] key= form", read_key_from_config(p3) == "ffffffffffffffffffffffffffffffff")
        p4 = os.path.join(td, "empty.ini")
        with open(p4, "w") as f:
            f.write("[vni]\nnothing = 1\n")
        check("config: missing key returns None", read_key_from_config(p4) is None)

    print("\n" + ("ALL TESTS PASSED" if ok else "TESTS FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

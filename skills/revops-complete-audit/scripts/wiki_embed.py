#!/usr/bin/env python3
"""Static word vectors for wiki search, in the standard library only.

A static embedding model gives every word piece one fixed vector; a text's vector is the mean of its pieces' vectors,
scaled to length 1. Two texts about the same thing get close vectors even when they share no words ("reps hold deals
back to next quarter" and "sandbagging"), which is what BM25 cannot see.

The table is potion-base-4M by Minish Lab (MIT licence, https://huggingface.co/minishlab/potion-base-4M), revision
9b3cff4, made with model2vec from BAAI/bge-base-en-v1.5's vocabulary. It is stored in wiki_vectors.bin with each row
rounded to signed bytes and one float scale per row (about 4 MB; LICENSE-wiki-vectors.txt carries its notice).

  wiki_embed.py build SNAPSHOT_DIR [OUT]   # write wiki_vectors.bin from a model2vec snapshot (config.json,
                                           # tokenizer.json, model.safetensors); only needed to change the model
  wiki_embed.py encode "some text"         # print the vector, to compare with model2vec's StaticModel.encode

File layout: b"RWV1", a little-endian uint32 header length, a JSON header (model, revision, licence, dim, vocab,
unk), the vocabulary as UTF-8 lines, one float32 scale per row, then the int8 rows.
"""
import array
import json
import math
import os
import re
import struct
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "wiki_vectors.bin")
MAGIC = b"RWV1"
MAX_WORD = 100  # longer words become the unknown token, as in BERT's WordPiece


def _is_punct(ch):
    cp = ord(ch)
    if 33 <= cp <= 47 or 58 <= cp <= 64 or 91 <= cp <= 96 or 123 <= cp <= 126:
        return True
    return unicodedata.category(ch).startswith("P")


def _is_cjk(cp):
    return (0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or 0x20000 <= cp <= 0x2A6DF or 0x2A700 <= cp <= 0x2B73F
            or 0x2B740 <= cp <= 0x2B81F or 0x2B820 <= cp <= 0x2CEAF or 0xF900 <= cp <= 0xFAFF
            or 0x2F800 <= cp <= 0x2FA1F)


ASCII_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
ASCII_WORD = re.compile(r"[a-z0-9]+|[!-/:-@\[-`{-~]")


def basic_words(text):
    """BERT's uncased pre-tokenisation: drop control characters, split CJK characters and punctuation apart,
    lower-case and strip accents, split on white space. Plain ASCII text takes a regex path that gives the same words."""
    if text.isascii():
        return ASCII_WORD.findall(ASCII_CONTROL.sub("", text).lower())
    return _basic_words_any(text)


def _basic_words_any(text):
    """basic_words for any text, one character at a time."""
    out = []
    for ch in text:
        cp = ord(ch)
        if cp == 0 or cp == 0xFFFD:
            continue
        cat = unicodedata.category(ch)
        if ch in " \t\n\r" or cat == "Zs":
            out.append(" ")
        elif cat.startswith("C"):
            continue
        elif _is_cjk(cp):
            out.append(" %s " % ch)
        else:
            out.append(ch)
    words = []
    for tok in "".join(out).lower().split():
        tok = "".join(c for c in unicodedata.normalize("NFD", tok) if unicodedata.category(c) != "Mn")
        cur = []
        for ch in tok:
            if _is_punct(ch):
                if cur:
                    words.append("".join(cur))
                    cur = []
                words.append(ch)
            else:
                cur.append(ch)
        if cur:
            words.append("".join(cur))
    return words


class Vectors:
    """The word-piece table: encode(text) -> unit vector (list of floats), or None when no piece is known."""

    def __init__(self, path=DEFAULT):
        with open(path, "rb") as fh:
            data = fh.read()
        if data[:4] != MAGIC:
            raise ValueError("%s is not a word-vector file" % path)
        n = struct.unpack("<I", data[4:8])[0]
        self.header = json.loads(data[8:8 + n].decode("utf-8"))
        self.dim, size = self.header["dim"], self.header["vocab"]
        pos = 8 + n
        vocab_len = self.header["vocab_bytes"]
        tokens = data[pos:pos + vocab_len].decode("utf-8").split("\n")
        if len(tokens) != size:
            raise ValueError("vocabulary has %d entries, header says %d" % (len(tokens), size))
        self.vocab = {t: i for i, t in enumerate(tokens)}
        self.unk = self.vocab.get(self.header.get("unk", "[UNK]"))
        pos += vocab_len
        self.scale = array.array("f")
        self.scale.frombytes(data[pos:pos + 4 * size])
        if sys.byteorder != "little":
            self.scale.byteswap()
        pos += 4 * size
        self.rows = memoryview(array.array("b", data[pos:pos + size * self.dim]))
        if len(self.rows) != size * self.dim:
            raise ValueError("%s is truncated" % path)
        self._piece_cache = {}
        self._row_cache = {}

    def pieces(self, word):
        """Greedy longest-match WordPiece ids for one word (the unknown id when it cannot be split)."""
        if word in self._piece_cache:
            return self._piece_cache[word]
        if len(word) > MAX_WORD:
            ids = [self.unk]
        else:
            ids, start = [], 0
            while start < len(word):
                end, hit = len(word), None
                while start < end:
                    sub = word[start:end] if start == 0 else "##" + word[start:end]
                    if sub in self.vocab:
                        hit = self.vocab[sub]
                        break
                    end -= 1
                if hit is None:
                    ids = [self.unk]
                    break
                ids.append(hit)
                start = end
        if len(self._piece_cache) < 200000:
            self._piece_cache[word] = ids
        return ids

    def ids(self, text):
        return [i for w in basic_words(text) for i in self.pieces(w) if i is not None and i != self.unk]

    def row(self, i):
        """Token i's vector as floats (decoded once)."""
        r = self._row_cache.get(i)
        if r is None:
            s = self.scale[i]
            r = self._row_cache[i] = [x * s for x in self.rows[i * self.dim:(i + 1) * self.dim]]
        return r

    def encode(self, text):
        ids = self.ids(text)
        if not ids:
            return None
        acc = [math.fsum(col) for col in zip(*map(self.row, ids))]
        norm = math.sqrt(math.fsum(x * x for x in acc))
        return [x / norm for x in acc] if norm else None


def build(snapshot, out=DEFAULT):
    """wiki_vectors.bin from a model2vec snapshot folder: rows rounded to int8 with a per-row float32 scale."""
    with open(os.path.join(snapshot, "tokenizer.json"), encoding="utf-8") as fh:
        tok = json.load(fh)
    model = tok["model"]
    if model["type"] != "WordPiece" or not tok["normalizer"].get("lowercase"):
        raise SystemExit("only uncased WordPiece tokenizers are supported")
    vocab = sorted(model["vocab"].items(), key=lambda kv: kv[1])
    if [i for _, i in vocab] != list(range(len(vocab))):
        raise SystemExit("vocabulary ids are not 0..n-1")
    with open(os.path.join(snapshot, "model.safetensors"), "rb") as fh:
        n = struct.unpack("<Q", fh.read(8))[0]
        meta = json.loads(fh.read(n))
        emb = meta["embeddings"]
        if emb["dtype"] != "F32":
            raise SystemExit("expected float32 embeddings, got %s" % emb["dtype"])
        rows, dim = emb["shape"]
        fh.seek(8 + n + emb["data_offsets"][0])
        flat = array.array("f")
        flat.frombytes(fh.read(rows * dim * 4))
    if sys.byteorder != "little":
        flat.byteswap()
    if rows != len(vocab):
        raise SystemExit("table has %d rows for %d tokens" % (rows, len(vocab)))
    scales, q = array.array("f"), array.array("b")
    for r in range(rows):
        row = flat[r * dim:(r + 1) * dim]
        s = max(abs(x) for x in row) / 127.0 or 1.0
        scales.append(s)
        q.extend(max(-127, min(127, int(round(x / s)))) for x in row)
    words = "\n".join(t for t, _ in vocab).encode("utf-8")
    header = {"model": "minishlab/potion-base-4M", "revision": "9b3cff412d30be9ae8603fe10224c224f3401869",
              "licence": "MIT", "dim": dim, "vocab": rows, "vocab_bytes": len(words), "unk": model["unk_token"]}
    head = json.dumps(header, sort_keys=True).encode("utf-8")
    if sys.byteorder != "little":
        scales.byteswap()
    with open(out, "wb") as fh:
        fh.write(MAGIC + struct.pack("<I", len(head)) + head + words + scales.tobytes() + q.tobytes())
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if len(argv) >= 2 and argv[0] == "build":
        print(build(argv[1], *(argv[2:3] or [DEFAULT])))
        return 0
    if len(argv) == 2 and argv[0] == "encode":
        print(json.dumps(Vectors().encode(argv[1])))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

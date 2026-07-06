# -*- coding: utf-8 -*-
"""[1단계 엔트리포인트] 문서 → parsed/<DOC_ID>.chunks.json (파일 계약 #1)

사용:
  python parse_to_json.py <문서경로> <DOC_ID>
예:
  python parse_to_json.py /docs/공정백과_조립.docx ENCY01
"""
import sys, os, json
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("common", "1_parsing"):
    sys.path.insert(0, os.path.join(_ROOT, _p))

import config
from parser_adapter import parse_to_chunks


def main():
    if len(sys.argv) < 3:
        print(__doc__); return
    path, doc_id = sys.argv[1], sys.argv[2]
    chunks = parse_to_chunks(path)
    out = {"doc_id": doc_id, "source_path": path, "chunks": chunks}
    dst = os.path.join(config.PARSED_DIR, f"{doc_id}.chunks.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"[저장] {dst}  (청크 {len(chunks)}개)")


if __name__ == "__main__":
    main()

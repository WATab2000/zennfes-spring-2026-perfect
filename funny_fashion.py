#!/usr/bin/env python3
"""
funny_fashion.py - 服装VTOラッパー（汎用1ステップ実行）
使い方: python3 funny_fashion.py <画像パス> <カテゴリ> <参照画像URL>
  カテゴリ: upper_body | lower_body | full_body
"""
import sys
import os
import io
import json
import time
import tempfile
import urllib.request
import urllib.error
from urllib.parse import urlparse

API_KEY = os.getenv("PERFECT_CORP_API_KEY")
BASE_URL = "https://yce-api-01.makeupar.com"

VALID_CATEGORIES = ("upper_body", "lower_body", "full_body")

_ALLOWED_SCHEMES = {"https"}
_ALLOWED_HOSTS = {
    "upload.wikimedia.org",
    "commons.wikimedia.org",
    "upload.wikipedia.org",
}


def _validate_https_url(url):
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"安全でないURLスキーム: {parsed.scheme!r} ({url[:80]})")


def _api_call(method, path_or_url, body=None, headers=None, binary=None):
    url = path_or_url if path_or_url.startswith("http") else f"{BASE_URL}{path_or_url}"
    data = binary if binary is not None else (json.dumps(body).encode() if body else None)
    h = headers or {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            detail = json.loads(raw)
        except ValueError:
            detail = {"raw": raw.decode(errors="replace")}
        print(f"APIエラー (HTTP {e.code})", file=sys.stderr)
        return e.code, detail


def upload_file(image_path, feature):
    size = os.path.getsize(image_path)
    ct = "image/png" if image_path.endswith(".png") else "image/jpeg"
    _, resp = _api_call("POST", f"/s2s/v2.0/file/{feature}", {
        "files": [{"content_type": ct, "file_name": os.path.basename(image_path), "file_size": size}]
    })
    info = resp["data"]["files"][0]
    put = info["requests"][0]
    with open(image_path, "rb") as f:
        data = f.read()
    _validate_https_url(put["url"])
    _api_call("PUT", put["url"], binary=data, headers={k: str(v) for k, v in put["headers"].items()})
    return info["file_id"]


def fetch_and_upload_ref(ref_url):
    """URLから参照画像をダウンロード・JPEG変換してアップロードし ref_file_id を返す"""
    parsed = urlparse(ref_url)
    if parsed.scheme not in _ALLOWED_SCHEMES or parsed.hostname not in _ALLOWED_HOSTS:
        print(f"エラー: 許可されていないURL: {ref_url}", file=sys.stderr)
        sys.exit(1)

    from PIL import Image
    req = urllib.request.Request(ref_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as r:
        img = Image.open(io.BytesIO(r.read())).convert("RGB")
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        img.save(tmp_path, "JPEG", quality=95)
        return upload_file(tmp_path, "cloth-v3")
    finally:
        os.unlink(tmp_path)


def poll(endpoint, task_id, max_wait=90):
    for _ in range(max_wait // 3):
        time.sleep(3)
        _, resp = _api_call("GET", f"/s2s/v2.0/task/{endpoint}/{task_id}")
        st = resp["data"]["task_status"]
        if st == "success":
            return resp["data"]["results"]["url"]
        if st in ("failed", "error"):
            raise RuntimeError(f"タスク失敗: {resp['data'].get('error_message') or resp['data'].get('error')}")
    raise TimeoutError("タイムアウト")


def main():
    if not API_KEY:
        print("エラー: PERFECT_CORP_API_KEY が設定されていません")
        sys.exit(1)
    if len(sys.argv) < 4:
        print("使い方: python3 funny_fashion.py <画像パス> <カテゴリ> <参照画像URL>")
        print(f"カテゴリ: {' | '.join(VALID_CATEGORIES)}")
        sys.exit(1)

    image_path, category, ref_url = sys.argv[1], sys.argv[2], sys.argv[3]

    abs_image_path = os.path.realpath(image_path)
    allowed_dir = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
    if not abs_image_path.startswith(allowed_dir + os.sep) and abs_image_path != os.path.join(allowed_dir, os.path.basename(abs_image_path)):
        print(f"エラー: 許可されていないパス: {image_path}", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(abs_image_path):
        print(f"エラー: ファイルが見つかりません: {image_path}")
        sys.exit(1)
    if category not in VALID_CATEGORIES:
        print(f"エラー: カテゴリは {' / '.join(VALID_CATEGORIES)} のいずれか")
        sys.exit(1)

    print(f"  参照画像を取得中: {ref_url[:70]}...")
    ref_fid = fetch_and_upload_ref(ref_url)

    print(f"  ソース画像をアップロード中...")
    src_fid = upload_file(abs_image_path, "cloth-v3")

    _, resp = _api_call("POST", "/s2s/v2.0/task/cloth-v3", {
        "src_file_id": src_fid,
        "ref_file_id": ref_fid,
        "garment_category": category,
    })
    if resp.get("status") != 200:
        raise RuntimeError(f"タスク作成失敗: {resp}")

    print(f"  [{category}] VTO処理中...")
    result_url = poll("cloth-v3", resp["data"]["task_id"])

    from datetime import datetime
    results_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
    os.makedirs(results_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    output_path = os.path.join(results_dir, f"result_{timestamp}.jpg")

    _validate_https_url(result_url)
    with urllib.request.urlopen(result_url) as r:
        with open(output_path, "wb") as f:
            f.write(r.read())

    print(f"\n完了 → {output_path}")


if __name__ == "__main__":
    main()

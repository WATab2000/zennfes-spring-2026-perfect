"""
Perfect Corp Skin Analysis API - 動作確認スクリプト
使い方: python3 test_api.py <画像ファイルパス>
"""
import sys
import os
import json
import time
import urllib.request
import urllib.error
from urllib.parse import urlparse

API_KEY = os.getenv("PERFECT_CORP_API_KEY")
BASE_URL = "https://yce-api-01.makeupar.com"


def _validate_https_url(url):
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"安全でないURLスキーム: {parsed.scheme!r} ({url[:80]})")


def request(method, path, body=None, headers=None, url=None):
    target = url or f"{BASE_URL}{path}"
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(target, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"raw": raw.decode(errors="replace")}


def upload_file(image_path):
    size = os.path.getsize(image_path)
    ext = os.path.splitext(image_path)[1].lower()
    content_type = "image/png" if ext == ".png" else "image/jpeg"
    filename = os.path.basename(image_path)

    print(f"[1] ファイル登録: {filename} ({size} bytes)")
    status, resp = request(
        "POST", "/s2s/v2.0/file/skin-analysis",
        body={"files": [{"content_type": content_type, "file_name": filename, "file_size": size}]},
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
    )
    if status != 200:
        print(f"ファイル登録失敗 (HTTP {status})", file=sys.stderr)
        raise RuntimeError("ファイル登録に失敗しました")

    file_info = resp["data"]["files"][0]
    file_id = file_info["file_id"]
    put_info = file_info["requests"][0]
    put_url = put_info["url"]
    put_headers = {k: str(v) for k, v in put_info["headers"].items()}
    print(f"    file_id: {file_id[:40]}...")

    print(f"[2] S3アップロード中...")
    with open(image_path, "rb") as f:
        image_data = f.read()
    _validate_https_url(put_url)
    req = urllib.request.Request(put_url, data=image_data, method="PUT", headers=put_headers)
    try:
        with urllib.request.urlopen(req) as resp:
            print(f"    S3アップロード完了 (HTTP {resp.status})")
    except urllib.error.HTTPError as e:
        print(f"S3アップロード失敗 (HTTP {e.code})", file=sys.stderr)
        raise RuntimeError("S3アップロードに失敗しました")

    return file_id, content_type


def create_task(file_id):
    print(f"[3] スキン分析タスク作成...")
    status, resp = request(
        "POST", "/s2s/v2.0/task/skin-analysis",
        body={
            "src_file_id": file_id,
            "dst_actions": ["wrinkle", "pore", "texture", "acne"],
            "format": "json",
        },
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
    )
    if status != 200:
        print(f"タスク作成失敗 (HTTP {status})", file=sys.stderr)
        raise RuntimeError("タスク作成に失敗しました")
    task_id = resp["data"]["task_id"]
    print(f"    task_id: {task_id[:40]}...")
    return task_id


def poll_task(task_id, max_wait=60):
    print(f"[4] 結果待機中...")
    for i in range(max_wait // 3):
        time.sleep(3)
        status, resp = request(
            "GET", f"/s2s/v2.0/task/skin-analysis/{task_id}",
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        )
        task_status = resp.get("data", {}).get("task_status", "unknown")
        print(f"    ({(i+1)*3}s) status: {task_status}")
        if task_status == "success":
            return resp["data"]["results"]
        elif task_status in ("failed", "error"):
            print(f"タスク失敗: {resp}", file=sys.stderr)
            raise RuntimeError("タスク処理に失敗しました")
    raise TimeoutError("タイムアウト: 結果取得できませんでした")


def main():
    if not API_KEY:
        print("エラー: PERFECT_CORP_API_KEY が設定されていません (.env を確認してください)")
        sys.exit(1)

    if len(sys.argv) < 2:
        print("使い方: python3 test_api.py <画像ファイルパス>")
        sys.exit(1)

    image_path = sys.argv[1]
    abs_image_path = os.path.realpath(image_path)
    allowed_dir = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
    if not abs_image_path.startswith(allowed_dir + os.sep) and os.path.dirname(abs_image_path) != allowed_dir:
        print(f"エラー: 許可されていないパス: {image_path}", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(abs_image_path):
        print(f"エラー: ファイルが見つかりません: {image_path}")
        sys.exit(1)
    image_path = abs_image_path

    file_id, _ = upload_file(image_path)
    task_id = create_task(file_id)
    results = poll_task(task_id)

    print(f"\n[5] 結果:")
    for item in results.get("output", []):
        print(f"    {item['type']:10s} | score: {item.get('ui_score', 'N/A'):3} | raw: {item.get('raw_score', 'N/A')}")
    print(f"\n完了。詳細JSON: {json.dumps(results, indent=2, ensure_ascii=False)}")


if __name__ == "__main__":
    main()

"""pob-web의 broker.ts가 root.zip(PoB 데이터, 약 200MB)을 받는 동안 받은 양을 페이지에 알리게 고칩니다.

root.zip은 broker 워커 안에서 받아서 페이지(pob-run.ts)가 직접 볼 수 없습니다. 그래서 응답을 조금씩 읽으면서
BroadcastChannel(PROGRESS_CHANNEL)로 {loaded, total, done}을 보내게 바꿉니다. pob-run.ts가 이것으로 진행률과
멈춤 여부를 보여 줍니다. 고칠 자리를 못 찾으면 경고만 하고 그대로 둡니다 (그때 페이지는 걸린 시간만 보여 줍니다).

사용: python3 progress_patch.py <pob-web/packages/driver/src/js/broker.ts>
"""
import sys
from pathlib import Path

PROGRESS_CHANNEL = "poe-tools:pob-progress"

ANCHOR = "      rootZipData = await rootZip.arrayBuffer();\n"
REPLACEMENT = f"""      // PoE Tools: 받은 양을 페이지에 알리면서 조금씩 읽습니다 (tools/pob/progress_patch.py).
      const progress = new BroadcastChannel("{PROGRESS_CHANNEL}");
      const total = Number(rootZip.headers.get("content-length")) || 0;
      const reader = rootZip.body?.getReader();
      if (reader) {{
        // 크기를 알면(압축 전송이 아니면) 한 버퍼에 바로 담아서 메모리를 두 배로 쓰지 않습니다.
        let whole: Uint8Array | undefined =
          total > 0 && !rootZip.headers.get("content-encoding") ? new Uint8Array(total) : undefined;
        const chunks: Uint8Array[] = [];
        let loaded = 0;
        let lastPost = 0;
        for (;;) {{
          const {{ done, value }} = await reader.read();
          if (done) break;
          if (whole && loaded + value.byteLength <= whole.byteLength) {{
            whole.set(value, loaded);
          }} else {{
            if (whole) {{
              chunks.push(whole.subarray(0, loaded));
              whole = undefined;
            }}
            chunks.push(value);
          }}
          loaded += value.byteLength;
          const now = Date.now();
          if (now - lastPost > 200) {{
            lastPost = now;
            progress.postMessage({{ loaded, total, done: false }});
          }}
        }}
        if (whole && loaded === whole.byteLength) {{
          rootZipData = whole.buffer as ArrayBuffer;
        }} else {{
          if (whole) chunks.push(whole.subarray(0, loaded));
          const all = new Uint8Array(loaded);
          let offset = 0;
          for (const chunk of chunks) {{
            all.set(chunk, offset);
            offset += chunk.byteLength;
          }}
          rootZipData = all.buffer;
        }}
        progress.postMessage({{ loaded, total, done: true }});
      }} else {{
        rootZipData = await rootZip.arrayBuffer();
        progress.postMessage({{ loaded: rootZipData.byteLength, total, done: true }});
      }}
      progress.close();
"""


def main() -> int:
    path = Path(sys.argv[1])
    src = path.read_text(encoding="utf-8")
    if PROGRESS_CHANNEL in src:
        print("PoB 데이터 진행률: 이미 넣었음")
        return 0
    if ANCHOR not in src:
        print("경고: broker.ts에서 root.zip 받는 자리를 못 찾아서 진행률 표시를 넣지 않았습니다")
        return 0
    path.write_text(src.replace(ANCHOR, REPLACEMENT, 1), encoding="utf-8")
    print("PoB 데이터 진행률: broker.ts에 넣음")
    return 0


if __name__ == "__main__":
    sys.exit(main())

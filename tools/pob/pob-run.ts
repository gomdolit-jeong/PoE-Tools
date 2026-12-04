// PoE Tools 전용 PoB 시작 코드입니다. pob-web의 packages/driver/src/js/run.ts 대신 씁니다.
// 주소 #build=<PoB 코드> 가 있으면 그 빌드를 연 상태로 시작합니다.
import { gameData, isGame } from "pob-game";
import { Driver } from "./driver.ts";

declare const __RUN_VERSION__: string;
declare const __RUN_GAME__: string;

// 빌드할 때 정한 게임 (build.sh의 세 번째 인자 → vite.config.ts의 POB_GAME)
if (!isGame(__RUN_GAME__)) throw new Error(`알 수 없는 게임: ${__RUN_GAME__}`);
const game = __RUN_GAME__;
const status = document.querySelector("#status") as HTMLElement;

function show(message: string) {
  stopLoadingView();
  status.textContent = message;
  status.hidden = false;
}

// 시작 화면: PoB 데이터(root.zip)를 받은 양을 1초마다 다시 그려서, 받는 중인지 멈췄는지 알 수 있게 합니다.
// 받은 양은 broker.ts에 넣은 코드(progress_patch.py)가 PROGRESS_CHANNEL로 보내 줍니다.
const PROGRESS_CHANNEL = "poe-tools:pob-progress";
const STALL_SECONDS = 15;     // 받은 양이 이만큼 그대로면 멈춘 것 같다고 알립니다.
const SLOW_START_SECONDS = 60; // 다 받은 뒤 시작이 이만큼 넘게 걸리면 알립니다.
let stopLoadingView = () => {};

function mb(bytes: number): string {
  return (bytes / 1024 / 1024).toFixed(bytes < 10 * 1024 * 1024 ? 1 : 0);
}

function startLoadingView(): () => void {
  status.hidden = false;
  status.innerHTML = `
    <div class="load">
      <b class="load-title"></b>
      <div class="load-bar"><span></span></div>
      <small class="load-detail"></small>
      <small class="load-warn" hidden></small>
    </div>`;
  const title = status.querySelector(".load-title") as HTMLElement;
  const bar = status.querySelector(".load-bar") as HTMLElement;
  const fill = status.querySelector(".load-bar span") as HTMLElement;
  const detail = status.querySelector(".load-detail") as HTMLElement;
  const warn = status.querySelector(".load-warn") as HTMLElement;

  const startedAt = Date.now();
  let loaded = 0;
  let total = 0;
  let downloaded = false;
  let lastChangeAt = startedAt;  // 받은 양이 마지막으로 늘어난 때
  let doneAt = 0;
  let speed = 0;                 // 최근 받는 속도 (바이트/초)
  let lastSample = { at: startedAt, loaded: 0 };

  const channel = new BroadcastChannel(PROGRESS_CHANNEL);
  channel.onmessage = (e: MessageEvent<{ loaded: number; total: number; done: boolean }>) => {
    const now = Date.now();
    if (e.data.loaded > loaded) lastChangeAt = now;
    loaded = e.data.loaded;
    total = e.data.total;
    if (e.data.done && !downloaded) {
      downloaded = true;
      doneAt = now;
    }
    render();
  };

  const render = () => {
    const now = Date.now();
    if (now - lastSample.at >= 1000) {
      speed = ((loaded - lastSample.loaded) * 1000) / (now - lastSample.at);
      lastSample = { at: now, loaded };
    }

    if (downloaded) {
      const startSeconds = Math.floor((now - doneAt) / 1000);
      title.textContent = "데이터를 다 받았어요. PoB를 시작하는 중이에요…";
      fill.style.width = "100%";
      bar.classList.remove("unknown");
      detail.textContent = `${mb(loaded)}MB 받음`;
      warn.hidden = startSeconds < SLOW_START_SECONDS;
      warn.textContent = "시작이 오래 걸리고 있어요. 계속 이 화면이면 새로고침(F5)해 주세요.";
      return;
    }

    title.textContent = loaded > 0 ? "PoB 데이터를 받는 중이에요…" : "PoB 데이터를 받기 시작하는 중이에요…";
    if (total > 0) {
      const percent = Math.min(100, (loaded / total) * 100);
      fill.style.width = `${percent.toFixed(1)}%`;
      bar.classList.remove("unknown");
      detail.textContent = `${mb(loaded)} / ${mb(total)}MB (${percent.toFixed(0)}%)`;
    } else {
      // 전체 크기를 모르면(진행률 코드가 빠졌거나 크기 정보가 없으면) 막대를 왕복시키고 받은 양만 보여 줍니다.
      bar.classList.add("unknown");
      detail.textContent = loaded > 0 ? `${mb(loaded)}MB 받음` : "처음에는 200MB 정도라 시간이 걸려요";
    }
    if (loaded > 0 && speed > 0) detail.textContent += ` · ${mb(speed)}MB/s`;

    const stalled = Math.floor((now - lastChangeAt) / 1000);
    warn.hidden = stalled < STALL_SECONDS;
    warn.textContent = loaded > 0
      ? `${stalled}초째 받은 양이 그대로예요. 인터넷 연결을 확인하거나 새로고침(F5)해 주세요.`
      : `${stalled}초째 응답이 없어요. 인터넷 연결을 확인하거나 새로고침(F5)해 주세요.`;
  };

  render();
  const timer = window.setInterval(render, 1000);
  return () => {
    window.clearInterval(timer);
    channel.close();
  };
}

// (터치 기기용, PC는 아래 addDirectKoreanInput을 씁니다)
// PoB 화면은 캔버스라 브라우저 한글 입력기가 켜지지 않습니다. 한글 검색이 되는 아이템 목록 검색칸을 누르거나 오른쪽 아래
// "한글 입력" 버튼을 누르면 작은 창이 뜨고, 거기서 한글을 치고 Enter를 누르면 글자를 하나씩 키 입력으로 보내서
// PoB에서 고른 입력칸에 들어갑니다. (붙여넣기 이벤트로는 PoB 입력칸까지 전달되지 않아서 키 입력을 씁니다.)
// 입력칸을 누른 것은 캔버스 안의 일이라, PoB의 EditControl.lua에 넣은 코드(korean_tooltips.py)가
// 창 제목을 EDIT_CLICK_SIGNAL로 바꾸는 방법으로 알려 줍니다.
const EDIT_CLICK_SIGNAL = "poe-tools:edit-click";
const AUTO_OPEN_KEY = "poe-tools:ko-auto-open";
let openKoreanInput: (() => void) | undefined;

function readAutoOpen(): boolean {
  try {
    return localStorage.getItem(AUTO_OPEN_KEY) !== "off";
  } catch {
    return true;
  }
}

function addKoreanInput(): void {
  const open = document.createElement("button");
  open.type = "button";
  open.id = "ko-open";
  open.textContent = "한글 입력";
  open.title = "PoB 입력칸을 먼저 클릭한 뒤 누르세요";

  const dialog = document.createElement("form");
  dialog.id = "ko-dialog";
  dialog.hidden = true;
  dialog.innerHTML = `
    <b>PoB 입력칸에 한글 넣기</b>
    <small>PoB에서 글자를 넣을 칸(아이템 검색 등)을 먼저 클릭한 뒤 쓰세요.</small>
    <input type="text" class="ko-text" aria-label="PoB 입력칸에 넣을 한글" placeholder="예: 카메리아" autocomplete="off" />
    <span class="ko-buttons">
      <label class="ko-auto"><input type="checkbox" /> 아이템 검색칸을 누르면 자동으로 열기</label>
      <button type="submit">넣기 (Enter)</button><button type="button" class="ko-close">닫기 (Esc)</button>
    </span>`;
  const input = dialog.querySelector(".ko-text") as HTMLInputElement;
  const auto = dialog.querySelector(".ko-auto input") as HTMLInputElement;
  auto.checked = readAutoOpen();
  auto.addEventListener("change", () => {
    try {
      localStorage.setItem(AUTO_OPEN_KEY, auto.checked ? "on" : "off");
    } catch {
      // 저장할 수 없으면 이번 화면에서만 적용합니다.
    }
  });

  const close = () => {
    dialog.hidden = true;
    input.value = "";
    // 다시 PoB를 바로 조작할 수 있게 포커스를 돌려줍니다.
    document.querySelector<HTMLElement>("#window [tabindex]")?.focus();
  };
  const showDialog = () => {
    dialog.hidden = false;
    input.focus();
  };
  open.addEventListener("click", showDialog);
  openKoreanInput = () => {
    if (auto.checked) showDialog();
  };
  // PoB의 다른 곳을 누르면 창을 닫습니다. (입력칸을 누른 경우는 신호가 뒤따라 와서 다시 열립니다.)
  document.querySelector("#window")?.addEventListener("pointerdown", () => {
    if (!dialog.hidden) {
      dialog.hidden = true;
      input.value = "";
    }
  }, true);
  dialog.querySelector(".ko-close")!.addEventListener("click", close);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Escape") close();
  });

  // PoB가 문서 전체의 붙여넣기를 가로채므로, 이 칸에 붙여넣을 때는 PoB로 보내지 않습니다.
  window.addEventListener("paste", (e) => {
    if (e.target === input) e.stopImmediatePropagation();
  }, true);

  dialog.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value;
    const target = document.querySelector<HTMLElement>("#window [tabindex]");
    if (!text || !target) return close();
    target.focus();
    for (const char of text) {
      target.dispatchEvent(new KeyboardEvent("keydown", { key: char, bubbles: true, cancelable: true }));
      target.dispatchEvent(new KeyboardEvent("keyup", { key: char, bubbles: true, cancelable: true }));
    }
    close();
  });
  document.body.append(open, dialog);
}

// 마우스가 있는 기기(PC)에서는 PoB 입력칸에 한글을 바로 칩니다.
// PoB 화면(#window의 tabindex 칸)은 모든 키 입력을 막고 PoB로 보내서 브라우저 한글 입력기가 조합을 못 합니다.
// 그래서 PoB 화면에 포커스가 오면 그 안에 1픽셀짜리 숨긴 입력칸을 두고 포커스를 옮겨 입력기를 켭니다.
// - 조합 중인 키(Process, 한/영 등)는 PoB로 가지 않게 막습니다.
// - 조합 중인 글자가 바뀔 때마다 앞서 보낸 글자와 비교해, 다른 만큼 Backspace로 지우고 새 글자를 키 입력으로 보냅니다.
//   (Backspace는 EditControl.lua에서 한글 한 글자를 통째로 지우게 고쳐 둠: korean_tooltips.py의 EDIT_PATCHES)
// - 영어 등 조합 없는 키는 지금처럼 숨긴 입력칸에서 PoB 화면으로 그대로 전달됩니다.
function addDirectKoreanInput(container: HTMLElement): void {
  const ours = new WeakSet<Event>();
  const wrapper = document.createElement("span");
  wrapper.contentEditable = "false";
  wrapper.style.cssText = "position:absolute;left:0;top:0;width:1px;height:1px;overflow:hidden;opacity:0;pointer-events:none;";
  const sink = document.createElement("textarea");
  sink.tabIndex = -1;
  sink.spellcheck = false;
  sink.autocomplete = "off";
  sink.setAttribute("autocorrect", "off");
  sink.setAttribute("autocapitalize", "off");
  sink.setAttribute("aria-hidden", "true");
  sink.style.cssText = "width:1px;height:1px;padding:0;margin:0;border:0;resize:none;outline:none;";
  wrapper.appendChild(sink);

  const MODE_KEYS = new Set(["HangulMode", "HanjaMode", "KanaMode", "Alphanumeric", "Convert", "NonConvert"]);
  const INPUT_KEYS: Record<string, string> = {
    insertParagraph: "Enter",
    insertLineBreak: "Enter",
    deleteContentBackward: "Backspace",
    deleteContentForward: "Delete",
  };
  const composing = (e: KeyboardEvent) => e.isComposing || e.key === "Process" || e.keyCode === 229;

  const press = (key: string) => {
    for (const kind of ["keydown", "keyup"]) {
      const event = new KeyboardEvent(kind, { key, bubbles: true, cancelable: true });
      ours.add(event);
      sink.dispatchEvent(event);
    }
  };
  const type = (text: string) => {
    for (const char of text) press(char);
  };

  // PoB 화면에 포커스가 오면 숨긴 입력칸으로 옮깁니다.
  container.addEventListener("focus", () => {
    if (wrapper.parentNode !== container) container.appendChild(wrapper);
    sink.focus({ preventScroll: true });
  });

  // 입력기가 쓰는 키는 PoB 화면까지 가지 않게 막습니다 (PoB 화면이 키를 막으면 조합이 깨집니다).
  // 조합 전에 눌려 있던 키는 PoB에 눌린 채로 남지 않게 떼어 줍니다.
  const held = new Map<string, string>();
  for (const kind of ["keydown", "keyup"] as const) {
    document.addEventListener(kind, (e) => {
      if (ours.has(e) || e.target !== sink) return;
      if (composing(e) || MODE_KEYS.has(e.key)) {
        e.stopImmediatePropagation();
        if (kind === "keyup" && held.has(e.code)) {
          const release = new KeyboardEvent("keyup", { key: held.get(e.code), code: e.code, bubbles: true, cancelable: true });
          ours.add(release);
          held.delete(e.code);
          sink.dispatchEvent(release);
        }
      } else if (e.code) {
        if (kind === "keydown") held.set(e.code, e.key);
        else held.delete(e.code);
      }
    }, true);
  }

  // 조합 중인 글자를 PoB 입력칸에 바로 보여 줍니다.
  let shown: string[] = [];
  let active = false;
  const show = (text: string) => {
    const chars = [...text];
    let same = 0;
    while (same < shown.length && same < chars.length && shown[same] === chars[same]) same++;
    for (let i = same; i < shown.length; i++) press("Backspace");
    type(chars.slice(same).join(""));
    shown = chars;
  };
  sink.addEventListener("compositionstart", () => {
    active = true;
    shown = [];
  });
  sink.addEventListener("compositionupdate", (e) => show(e.data ?? ""));
  sink.addEventListener("compositionend", (e) => {
    show(e.data ?? "");
    shown = [];
    active = false;
    setTimeout(() => {
      if (!active) sink.value = "";
    });
  });

  // 조합 없이 입력칸에 바로 들어오려는 글자(입력기 직접 입력 등)도 키 입력으로 바꿔 보냅니다.
  sink.addEventListener("beforeinput", (e) => {
    if (e.isComposing || active) return;
    if (e.inputType === "insertText" && e.data) {
      e.preventDefault();
      type(e.data);
    } else if (INPUT_KEYS[e.inputType]) {
      e.preventDefault();
      press(INPUT_KEYS[e.inputType]);
    }
  });

  // 붙일 때 이미 PoB 화면에 포커스가 있으면 바로 옮깁니다.
  if (document.activeElement === container) {
    container.appendChild(wrapper);
    sink.focus({ preventScroll: true });
  }
}

function buildCodeFromHash(): string | undefined {
  const hash = window.location.hash;
  const code = hash.startsWith("#build=") ? hash.slice("#build=".length) : undefined;
  // PoB 코드는 base64url 문자만 씁니다. 그 밖의 값(주소 등)은 무시합니다.
  return code && /^[A-Za-z0-9_=-]+$/.test(code) ? code : undefined;
}

async function main(): Promise<void> {
  if (!window.crossOriginIsolated) {
    // coi-serviceworker가 아직 붙지 않았습니다. 서비스 워커가 페이지를 한 번 새로고침합니다.
    show("PoB를 준비하는 중이에요… 잠시 뒤에도 이 화면이면 새로고침해 주세요.");
    return;
  }

  stopLoadingView = startLoadingView();
  const assetPrefix = new URL(`data/games/${game}/versions/${__RUN_VERSION__}`, document.baseURI).href;

  const driver = new Driver("release", assetPrefix, {
    onError: (error) => {
      console.error(error);
      show(`PoB 실행 중 오류가 났어요: ${String(error)}`);
    },
    onFrame: () => {},
    // 사이트 밖으로 나가는 요청(pobb.in 불러오기, 캐릭터 가져오기 등)은 브라우저가 허용하는 곳만 됩니다.
    onFetch: async (url, headers, body) => {
      try {
        const r = await fetch(url, { method: body ? "POST" : "GET", body, headers });
        return { body: await r.text(), error: undefined, headers: Object.fromEntries(r.headers.entries()), status: r.status };
      } catch (e) {
        return { body: "", error: e instanceof Error ? e.message : String(e), headers: {}, status: undefined };
      }
    },
    onOAuthAuthorize: () => Promise.reject(new Error("이 사이트의 PoB에서는 계정 연결을 지원하지 않아요.")),
    onOAuthLogout: () => {},
    onTitleChange: (title) => {
      if (title === EDIT_CLICK_SIGNAL) {
        openKoreanInput?.();
        return;
      }
      document.title = title || "Path of Building";
    },
  });

  await driver.start({
    userDirectory: gameData[game].userDirectory,
    settingsRootElement: gameData[game].settingsRootElement,
    cloudflareKvPrefix: "/api/kv/",
    cloudflareKvAccessToken: undefined,
    cloudflareKvUserNamespace: undefined,
  });

  const code = buildCodeFromHash();
  if (code) await driver.loadBuildFromCode(code);

  stopLoadingView();
  status.hidden = true;
  await driver.attachToDOM(document.querySelector("#window") as HTMLElement);
  // PC는 PoB 입력칸에 한글을 바로 치고, 터치 기기는 지금처럼 "한글 입력" 창을 씁니다.
  const pobScreen = document.querySelector<HTMLElement>("#window [tabindex]");
  if (pobScreen && matchMedia("(pointer: fine)").matches) addDirectKoreanInput(pobScreen);
  else addKoreanInput();
}

void main().catch((error) => {
  console.error("PoB startup failed", error);
  show(`PoB를 시작하지 못했어요: ${error instanceof Error ? error.message : String(error)}`);
});

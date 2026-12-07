const el = id => document.getElementById(id) ||
  window.documentPictureInPicture?.window?.document.getElementById(id);
initRecording();

const video = el('video'), result = el('result'), status = el('status'), answer = el('answer');
const stop = el('stop'), start = el('start'), float = el('float');
const canvas = el('capturedFrame');
const read = el('read'), review = el('review');
let previousSolution = '';
let answerMarkdown = '';

function showAnswer(text, formatCode = false) {
  answerMarkdown = text;
  if (!formatCode) {
    answer.textContent = text;
    return;
  }
  const fragment = document.createDocumentFragment();
  const fences = /^```[^\r\n]*\r?\n([\s\S]*?)^```[ \t]*\r?$/gm;
  let offset = 0;
  for (const match of text.matchAll(fences)) {
    fragment.append(text.slice(offset, match.index));
    const code = document.createElement('code');
    code.textContent = match[1].trimEnd();
    const block = document.createElement('pre');
    block.append(code);
    fragment.append(block);
    offset = match.index + match[0].length;
  }
  fragment.append(text.slice(offset));
  answer.replaceChildren(fragment);
}
const toggleKey = el('toggleKey');
const savedToggle = localStorage.getItem('toggleShortcut');
if (Array.from(toggleKey.options).some(option => option.value === savedToggle)) toggleKey.value = savedToggle;
el('toggleKeyHint').textContent = toggleKey.selectedOptions[0].textContent;
const readKey = el('readKey');
readKey.value = localStorage.getItem('readShortcut') === 'Option6' ? 'Option6' : 'Option1';
el('readKeyHint').textContent = readKey.selectedOptions[0].textContent;
let keys, stream, pending, session = 0, source = '', answerReady = false;
el('source').value = new URLSearchParams(location.search).get('source') || '';
const panelId = crypto.randomUUID();
el('sourceOptions').open = Boolean(el('source').value);
let hasKey = false, nativePanel = false;
let panelHidden = false;
const panelHeaders = { 'Content-Type': 'application/json', 'X-Panel-Id': panelId };
function closeNativePanel() {
  keys?.close();
  keys = null;
  panelHidden = false;
  if (nativePanel) float.hidden = true;
  el('hidePanel').disabled = true;
  if (nativePanel) fetch('/panel/close', {method:'POST', headers:panelHeaders, body:'{}', keepalive:true}).catch(() => {});
}
try {
  ({ hasKey, nativePanel } = await (await fetch('/config')).json());
  el('credentials').hidden = hasKey;
  if (!nativePanel && window.documentPictureInPicture) {
    float.textContent = 'Mở cửa sổ nổi';
    float.hidden = false;
  }
  el('readSource').disabled = start.disabled = float.disabled = false;
  el('options').hidden = el('shortcuts').hidden = !nativePanel;
  if (matchMedia('(max-width: 780px)').matches) el('shortcuts').open = false;
} catch { status.textContent = 'Máy chủ cục bộ chưa sẵn sàng.'; }

function releaseCapture() {
  stream?.getTracks().forEach(track => track.stop());
  video.srcObject = stream = null;
}

function finish(message) {
  previousSolution = '';
  source = '';
  el('readSource').disabled = false;
  review.disabled = read.disabled = true;
  closeNativePanel();
  canvas.width = 0;
  el('capturePreview').hidden = true;
  el('capturePreview').open = false;
  el('preview').disabled = false;
  session++;
  releaseCapture();
  pending?.abort();
  pending = null;
  stop.textContent = 'Dừng đọc';
  start.disabled = false;
  stop.disabled = true;
  result.classList.remove('connected');
  status.textContent = message;
}
stop.onclick = () => finish('Đã dừng đọc đề.');
window.addEventListener('pagehide', () => finish('Đã dừng.'));

read.onclick = () => analyze(false);
review.onclick = () => analyze(true);

async function analyze(reviewing) {
  if (read.disabled || (!source && !stream) || pending) return;
  const id = session;
  el('readSource').disabled = review.disabled = read.disabled = true;
  const lastAnswer = reviewing && answerReady ? answerMarkdown : '';
  if (!lastAnswer) {
    answerReady = false;
    showAnswer('');
  }
  pending = new AbortController();
  try {
    const payload = {key: el('key').value.trim()};
    if (reviewing) {
      payload.mode = 'review';
      payload.context = previousSolution;
    } else {
      previousSolution = '';
    }
    if (source) {
      payload.source = source;
      status.textContent = 'Đang đọc văn bản từ đường dẫn…';
    } else {
      const scale = Math.min(1, 2560 / Math.max(video.videoWidth, video.videoHeight));
      canvas.width = Math.round(video.videoWidth * scale);
      canvas.height = Math.round(video.videoHeight * scale);
      canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
      el('capturePreview').hidden = false;
      payload.image = canvas.toDataURL('image/jpeg', 0.88);
      status.textContent = 'Đang chờ Gemini trả lời ảnh vừa chụp…';
    }
    const response = await fetch('/solve', { method: 'POST', headers: { ...panelHeaders, Accept: 'application/x-ndjson' },
      body: JSON.stringify(payload), signal: pending.signal });
    if (!response.ok) throw Error((await response.json()).error || 'Yêu cầu thất bại.');
    let buffer = '', text = '', done = false;
    for await (const chunk of response.body.pipeThrough(new TextDecoderStream())) {
      if (id !== session) return;
      buffer += chunk;
      const lines = buffer.split('\n');
      buffer = lines.pop();
      for (const line of lines) {
        const event = JSON.parse(line);
        if (event.error) throw Error(event.error);
        if (event.status) status.textContent = event.status;
        if (event.delta) {
          text += event.delta;
          if (!'CHUA_CO_DE'.startsWith(text.trim())) {
            status.textContent = reviewing ? 'Gemini đang nhận xét code…' : 'Gemini đang viết lời giải…';
            showAnswer(text);
          }
        }
        if (event.done) done = true;
      }
    }
    if (id !== session) return;
    if (!done) throw Error('Luồng trả lời bị ngắt.');
    const readable = text.trim() !== 'CHUA_CO_DE';
    answerReady = readable;
    if (readable && !reviewing) previousSolution = text.slice(0, 12000);
    showAnswer(readable ? text : '', readable);
    if (reviewing) status.textContent = 'Nhận xét code';
    else status.textContent = readable ? 'Đã có lời giải. Bấm Đọc đề ngay khi cần đọc tiếp.' : 'Gemini chưa nhận ra đề. Kiểm tra lại nguồn đã chọn.';
  } catch (error) {
    if (id === session) {
      if (lastAnswer) {
        showAnswer(lastAnswer, true);
        answerReady = true;
      }
      status.textContent = error.message;
      if (nativePanel) await openNativePanel();
    }
  } finally {
    if (id === session) {
      pending = null;
      el('readSource').disabled = review.disabled = read.disabled = false;
    }
  }
}

async function prepareSource(id) {
  previousSolution = '';
  answerReady = false;
  showAnswer('');
  stop.textContent = 'Dừng đọc';
  stop.disabled = false;
  result.classList.add('connected');
  el('sourceOptions').open = false;
  status.textContent = nativePanel ? 'Bấm ' + readKey.selectedOptions[0].textContent + ' hoặc Đọc đề ngay để đọc đề.' : 'Bấm Đọc đề ngay để đọc đề.';
  previewing = false;
  el('preview').disabled = true;
  el('preview').textContent = 'Xem mẫu';
  review.disabled = read.disabled = true;
  if (nativePanel) await openNativePanel();
  if (id === session) review.disabled = read.disabled = false;
}

el('sourceForm').onsubmit = async event => {
  event.preventDefault();
  if (pending || el('readSource').disabled) return;
  const path = el('source').value.trim();
  if (!path) return;
  if (!hasKey && !el('key').value.trim()) { status.textContent = 'Nhập Gemini API key để bắt đầu.'; return; }
  const id = ++session;
  el('readSource').disabled = start.disabled = true;
  releaseCapture();
  canvas.width = 0;
  el('capturePreview').hidden = true;
  source = path;
  await prepareSource(id);
  if (id === session) await read.onclick();
};

start.onclick = async () => {
  if (!hasKey && !el('key').value.trim()) { status.textContent = 'Nhập Gemini API key để bắt đầu.'; el('key').focus(); return; }
  el('readSource').disabled = start.disabled = true;
  const id = ++session;
  try {
    const selected = await navigator.mediaDevices.getDisplayMedia({
      video: { displaySurface: 'window' }, audio: false, selfBrowserSurface: 'exclude', monitorTypeSurfaces: 'exclude', surfaceSwitching: 'exclude'
    });
    if (id !== session) {
      selected.getTracks().forEach(track => track.stop());
      return;
    }
    stream = selected;
    const track = stream.getVideoTracks()[0];
    if (!['browser', 'window'].includes(track.getSettings().displaySurface)) return finish('Chọn cửa sổ VS Code hoặc tab chứa đề.');
    track.onended = () => finish('Chrome đã dừng chia sẻ với trợ lý.');
    video.srcObject = stream;
    await video.play();
    if (id !== session) return;
    await prepareSource(id);
    if (id === session) el('readSource').disabled = false;
  } catch (error) {
    if (id !== session) return;
    if (error.name === 'NotAllowedError') {
      finish('Chưa được phép đọc màn hình. Bấm “Chọn cửa sổ hoặc tab”, chọn cửa sổ chứa đề rồi bấm “Chia sẻ” trong hộp thoại Chrome.');
      start.focus();
    } else if (error.name === 'NotReadableError') {
      finish('Chrome chưa đọc được hình ảnh. Kiểm tra quyền ghi màn hình của Google Chrome trong Cài đặt hệ thống → Quyền riêng tư & Bảo mật, rồi chọn lại cửa sổ.');
    } else {
      finish('Chưa đọc được nguồn đã chọn. ' + error.message);
    }
  }
};

let previewing = false;
const example = [
  'Brute force', '“I’d start by trying every starting position and extend it until I hit a repeated character. I’ll keep the longest valid length I find.”',
  'VI: Tôi thử từng vị trí bắt đầu, mở rộng đến khi gặp ký tự lặp và giữ lại độ dài lớn nhất.',
  '```python', 'def longest_unique(s):', '    best = 0', '    for left in range(len(s)):',
  '        seen = set()', '        for right in range(left, len(s)):',
  '            if s[right] in seen:', '                break', '            seen.add(s[right])',
  '            best = max(best, right - left + 1)', '    return best', '```',
  'Time: O(n²) in the worst case. For n distinct characters the inner loop takes n + (n - 1) + … + 1 steps. Auxiliary space: O(k), where k is the number of distinct characters in the input.',
  'VI: Thời gian O(n²) trong trường hợp xấu nhất. Bộ nhớ phụ O(k), với k là số ký tự khác nhau.',
  '', 'Optimized approach', '“We’re checking the same characters repeatedly. I can use a sliding window and remember each character’s last position to move past duplicates.”',
  'VI: Ta đang kiểm tra lại nhiều ký tự. Tôi dùng cửa sổ trượt và lưu vị trí gần nhất để bỏ qua ký tự lặp.',
  '```python', 'def longest_unique(s):', '    left = best = 0', '    last = {}',
  '    for right, ch in enumerate(s):', '        # Move past the duplicate only if it is inside the current window.',
  '        left = max(left, last.get(ch, -1) + 1)',
  '        best = max(best, right - left + 1)', '        last[ch] = right', '    return best', '```',
  'Time: O(n) on average, with one hash lookup and update per character. Auxiliary space: O(k) for the last-seen indices.',
  'VI: Thời gian trung bình O(n). Bộ nhớ phụ O(k) để lưu vị trí gần nhất.',
  '', 'Walkthrough', 'In "abba", the second b moves left from 0 to 2. At the final a, its previous index 0 is outside the window, so left stays at 2. The window "ba" has length 2, which ties the best.',
  'VI: Với "abba", chữ b thứ hai đẩy left từ 0 lên 2. Khi gặp a cuối, vị trí cũ 0 nằm ngoài cửa sổ nên left vẫn là 2. Cửa sổ "ba" dài 2, bằng độ dài lớn nhất.'
].join('\n');
el('preview').onclick = async () => {
  previewing = !previewing;
  el('preview').textContent = previewing ? 'Đóng mẫu' : 'Xem mẫu';
  if (previewing) await openNativePanel(true);
  else closeNativePanel();
};
function connectPanelEvents() {
  if (keys) return keys;
  const channel = new EventSource('/panel/keys?id=' + panelId);
  keys = channel;
  let reconnecting = false;
  channel.onmessage = event => {
    if (keys !== channel) return;
    if (event.data === 'read' || event.data === 'review') {
      if (previewing || (!source && !stream)) return;
      if (pending) {
        status.textContent = 'Đã nhận phím. Gemini đang xử lý yêu cầu trước.';
        void openNativePanel();
      } else {
        const action = event.data === 'review' ? review : read;
        action.click();
      }
      return;
    }
    panelHidden = event.data === 'hidden';
    const closed = event.data === 'closed';
    float.hidden = !(panelHidden || closed);
    float.textContent = closed ? 'Mở lại khung' : 'Hiện lại khung';
    el('hidePanel').disabled = closed;
    if (reconnecting) {
      reconnecting = false;
      if ((source || stream) && !pending && !answerReady) status.textContent = 'Bấm ' + readKey.selectedOptions[0].textContent + ' hoặc Đọc đề ngay để đọc đề.';
      if (event.data === 'closed') {
        void openNativePanel();
        return;
      }
    }
  };
  channel.onerror = () => {
    if (keys !== channel) return;
    reconnecting = true;
    if ((source || stream) && !pending) status.textContent = 'Đang nối lại phím tắt. Bạn có thể bấm Đọc đề ngay.';
  };
  return channel;
}
async function openNativePanel(show = false) {
  const channel = connectPanelEvents();
  float.disabled = true;
  try {
    const response = await fetch('/panel', {
      method: 'POST', headers: panelHeaders,
      body: JSON.stringify({startHidden: panelHidden && show !== true, show: show === true, status: previewing ? 'Lời giải mẫu' : status.textContent, answer: previewing ? example : answerMarkdown,
        toggleKey: toggleKey.value, readKey: (source || stream) && !previewing ? readKey.value : '', size: el('size').value, background: Number(el('opacity').value) / 100,
        codeOpacity: Number(el('codeOpacity').value) / 100, textOpacity: Number(el('textOpacity').value) / 100, pass: el('pass').checked})
    });
    if (!response.ok) throw Error('Không mở được lớp lời giải trên macOS.');
    if (channel === keys) el('hidePanel').disabled = false;
  } catch (err) { status.textContent = err.message; }
  finally { float.disabled = false; }
}
el('hidePanel').onclick = async () => {
  try {
    const response = await fetch('/panel/hide', {method:'POST', headers:panelHeaders, body:'{}'});
    if (!response.ok) throw Error();
  } catch { status.textContent = 'Chưa ẩn được khung. Hãy thử lại.'; }
};
toggleKey.onchange = () => {
  localStorage.setItem('toggleShortcut', toggleKey.value);
  el('toggleKeyHint').textContent = toggleKey.selectedOptions[0].textContent;
  if (keys) return openNativePanel();
};
readKey.onchange = () => {
  el('readKeyHint').textContent = readKey.selectedOptions[0].textContent;
  localStorage.setItem('readShortcut', readKey.value);
  if (keys && (source || stream)) {
    if (!pending && !answer.textContent) status.textContent = 'Bấm ' + readKey.selectedOptions[0].textContent + ' hoặc Đọc đề ngay để đọc đề.';
    return openNativePanel();
  }
};
const layout = el('size');
const savedLayout = localStorage.getItem('panelSize');
if (Array.from(layout.options).some(option => option.value === savedLayout)) layout.value = savedLayout;
function loadAppearance() {
  const side = ['right', 'left'].includes(layout.value);
  for (const id of ['opacity', 'codeOpacity', 'textOpacity']) {
    const slider = el(id);
    const setting = side ? 'sidePanel.' + id : id;
    const defaultValue = side || layout.value === 'medium' || id === 'codeOpacity' ? slider.defaultValue : (id === 'opacity' ? '18' : '35');
    slider.value = localStorage.getItem(setting) ?? defaultValue;
    const updateLabel = () => { el(id + 'Value').textContent = slider.value + '%'; };
    updateLabel();
    slider.oninput = updateLabel;
    slider.onchange = () => {
      localStorage.setItem(setting, slider.value);
      return openNativePanel();
    };
  }
}
loadAppearance();
el('lightBackground').onclick = () => {
  for (const [id, value] of [['opacity', '92'], ['textOpacity', '100'], ['codeOpacity', '80']]) {
    const slider = el(id);
    slider.value = value;
    slider.oninput();
    const side = ['right', 'left'].includes(layout.value);
    localStorage.setItem(side ? 'sidePanel.' + id : id, value);
  }
  return openNativePanel();
};
el('pass').onchange = openNativePanel;
layout.onchange = () => {
  localStorage.setItem('panelSize', layout.value);
  loadAppearance();
  openNativePanel();
};
float.onclick = async () => {
  if (nativePanel) return openNativePanel(true);
  if (!window.documentPictureInPicture) { status.textContent = 'Cần Chrome trên máy tính để mở cửa sổ nổi.'; return; }
  try {
    const pip = await documentPictureInPicture.requestWindow({ width: 500, height: 440 });
    pip.document.title = 'Lời giải';
    const style = pip.document.createElement('link');
    style.rel = 'stylesheet';
    style.href = new URL('/style.css', location.href).href;
    pip.document.head.append(style);
    pip.document.body.append(result);
    float.disabled = true;
    pip.addEventListener('pagehide', () => { el('resultSlot').prepend(result); float.disabled = false; }, { once: true });
  } catch (error) { status.textContent = 'Chưa mở được cửa sổ nổi. ' + error.message; }
};

function initRecording() {
  const audioSource = el('audioSource'), recordToggle = el('recordToggle'), recordStatus = el('recordStatus');
  const retryMic = el('retryMic');
  let recordingSession, recordingUrl;

  function releaseAudio(session) {
    for (const track of session.tracks) track.stop();
    if (session.context && session.context.state !== 'closed') void session.context.close().catch(() => {});
  }

  function endRecording(session, message) {
    if (recordingSession !== session) return;
    recordingSession = null;
    clearTimeout(session.waitHint);
    clearInterval(session.clock);
    releaseAudio(session);
    recordStatus.textContent = message;
    recordToggle.classList.remove('recording');
    recordToggle.textContent = 'Bắt đầu ghi âm';
    recordToggle.disabled = audioSource.disabled = false;
  }

  function stopRecording(session) {
    if (recordingSession !== session) return;
    if (!session.recorder) return endRecording(session, 'Đã hủy ghi âm.');
    recordToggle.disabled = true;
    recordStatus.textContent = 'Đang lưu bản thu…';
    if (session.recorder.state !== 'inactive') session.recorder.stop();
  }

  function captureAudioTrack(session, stream, missingMessage) {
    if (recordingSession !== session) {
      stream.getTracks().forEach(track => track.stop());
      throw Error('Đã hủy ghi âm.');
    }
    session.tracks.push(...stream.getTracks());
    const audio = stream.getAudioTracks()[0];
    if (!audio || audio.readyState === 'ended') throw Error(missingMessage);
    for (const track of stream.getTracks()) {
      track.addEventListener('ended', () => stopRecording(session), { once: true });
    }
    return new MediaStream([audio]);
  }

  function unsupportedRecording(error) {
    return error.name === 'NotSupportedError' || /not supported|unsupported/i.test(error.message);
  }

  function startAudioEncoder(stream) {
    const formats = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus'];
    for (const mimeType of formats) {
      if (!MediaRecorder.isTypeSupported?.(mimeType)) continue;
      try {
        const recorder = new MediaRecorder(stream, {mimeType});
        recorder.start(1000);
        return recorder;
      } catch (error) {
        if (!unsupportedRecording(error)) throw error;
      }
    }
    const recorder = new MediaRecorder(stream);
    recorder.start(1000);
    return recorder;
  }

  const recordingSupportHelp = {
    tab: 'Trình duyệt chưa hỗ trợ thu tiếng tab. Mở Meet Assistant bằng Chrome trên máy tính, hoặc chọn “Chỉ micro” để thu giọng của bạn.',
    mic: 'Trình duyệt chưa hỗ trợ thu micro ở trang này. Mở Meet Assistant bằng Chrome trên máy tính và cho phép dùng micro.',
    mix: 'Trình duyệt chưa ghép được hai nguồn âm. Hãy chọn “Chỉ tab Meet” hoặc “Chỉ micro”.',
    encode: 'Trình duyệt chưa tạo được bản thu với các định dạng âm thanh đã thử. Mở Meet Assistant bằng Chrome trên máy tính.'
  };

  function showPermissionWait(session, message, hint) {
    recordStatus.textContent = message;
    clearTimeout(session.waitHint);
    session.waitHint = setTimeout(() => {
      if (recordingSession === session) recordStatus.textContent = hint;
    }, 8000);
  }

  async function startRecording() {
    const session = {tracks: []};
    recordingSession = session;
    retryMic.hidden = true;
    const mode = audioSource.value;
    audioSource.disabled = true;
    recordToggle.textContent = 'Hủy';
    const inputs = [];
    let stage = 'tab';
    try {
      if (mode !== 'mic') {
        showPermissionWait(session, 'Đang chờ chọn tab. Chọn tab Meet, bật chia sẻ âm thanh rồi bấm Chia sẻ.',
          'Vẫn đang chờ cửa sổ chọn tab. Chuyển về cửa sổ Chrome có Meet Assistant. Bạn cũng có thể bấm Hủy và chọn “Chỉ micro” để thu giọng của mình.');
        if (!navigator.mediaDevices.getDisplayMedia) throw Error(recordingSupportHelp.tab);
        const tab = await navigator.mediaDevices.getDisplayMedia({
          video: {displaySurface: 'browser'}, audio: true, selfBrowserSurface: 'exclude',
          systemAudio: 'exclude', monitorTypeSurfaces: 'exclude'
        });
        inputs.push(captureAudioTrack(session, tab, 'Chưa ghi âm vì nguồn đã chia sẻ không có kênh âm thanh. Bấm Bắt đầu ghi âm, chọn mục Tab Chrome, chọn tab cuộc gọi, bật “Chia sẻ âm thanh của tab” rồi bấm Chia sẻ. Muốn thu riêng giọng mình, chọn “Chỉ micro”.'));
        if (tab.getVideoTracks()[0]?.getSettings().displaySurface !== 'browser') {
          throw Error('Hãy chọn một tab Chrome chứa cuộc gọi.');
        }
      }
      if (mode !== 'tab') {
        stage = 'mic';
        if (!navigator.mediaDevices.getUserMedia) throw Error(recordingSupportHelp.mic);
        showPermissionWait(session, 'Đang chờ micro. Bấm Cho phép nếu trình duyệt hỏi quyền.',
          'Vẫn đang chờ micro. Kiểm tra yêu cầu cấp quyền cạnh thanh địa chỉ, hoặc bấm Hủy để thử lại.');
        const mic = await navigator.mediaDevices.getUserMedia({audio: true});
        inputs.push(captureAudioTrack(session, mic, 'Không tìm thấy micro.'));
      }
      clearTimeout(session.waitHint);
      let input = inputs[0];
      if (inputs.length > 1) {
        stage = 'mix';
        recordStatus.textContent = 'Đang kết nối micro với tiếng tab…';
        if (!window.AudioContext) throw Error(recordingSupportHelp.mix);
        const context = session.context = new AudioContext();
        await context.resume();
        if (recordingSession !== session) return;
        const mix = context.createMediaStreamDestination();
        for (const stream of inputs) context.createMediaStreamSource(stream).connect(mix);
        input = mix.stream;
        session.tracks.push(...input.getTracks());
      }
      stage = 'encode';
      const recorder = session.recorder = startAudioEncoder(input);
      const chunks = [];
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      recorder.onerror = event => {
        session.failure = event.error && unsupportedRecording(event.error)
          ? recordingSupportHelp.encode : 'Ghi âm bị gián đoạn.';
        stopRecording(session);
      };
      recorder.onstop = () => {
        if (recordingSession !== session) return;
        if (session.failure || !chunks.length) return endRecording(session, session.failure || 'Bản thu chưa có dữ liệu.');
        const blob = new Blob(chunks, {type: recorder.mimeType || chunks[0].type});
        const oldUrl = recordingUrl;
        recordingUrl = URL.createObjectURL(blob);
        el('recordPlayer').src = el('recordDownload').href = recordingUrl;
        el('recordDownload').download = 'meet-' + new Date().toISOString().replace(/[:.]/g, '-') +
          (blob.type.includes('mp4') ? '.m4a' : blob.type.includes('ogg') ? '.ogg' : '.webm');
        el('recordResult').hidden = false;
        if (oldUrl) URL.revokeObjectURL(oldUrl);
        endRecording(session, 'Đã ghi xong. Bạn có thể nghe lại hoặc tải bản ghi.');
      };
      const startedAt = Date.now();
      const updateClock = () => {
        const seconds = Math.floor((Date.now() - startedAt) / 1000);
        el('recordClock').textContent = [Math.floor(seconds / 60), seconds % 60]
          .map(value => String(value).padStart(2, '0')).join(':');
      };
      updateClock();
      session.clock = setInterval(updateClock, 1000);
      recordStatus.textContent = 'Đang ghi âm · ' + audioSource.selectedOptions[0].textContent;
      recordToggle.textContent = 'Dừng ghi âm';
      recordToggle.classList.add('recording');
    } catch (error) {
      if (recordingSession !== session) return;
      endRecording(session, error.name === 'NotAllowedError' ? (stage === 'tab'
        ? 'Chưa chia sẻ tab. Bấm Bắt đầu ghi âm, chọn tab Meet rồi bấm Chia sẻ.'
        : 'Chưa có quyền micro. Mở quyền của trang cạnh thanh địa chỉ, cho phép Micro rồi thử lại.') :
        error.name === 'NotFoundError' ? 'Không tìm thấy thiết bị âm thanh.' :
        unsupportedRecording(error) ? recordingSupportHelp[stage] : error.message);
      if (stage === 'tab') {
        recordToggle.textContent = 'Chọn lại tab có âm thanh';
        retryMic.hidden = !navigator.mediaDevices.getUserMedia;
      }
    }
  }

  if (window.MediaRecorder && navigator.mediaDevices) {
    recordStatus.textContent = '';
    recordToggle.disabled = false;
    retryMic.onclick = () => {
      if (recordingSession) return;
      audioSource.value = 'mic';
      return startRecording();
    };
    audioSource.onchange = () => {
      retryMic.hidden = true;
      recordToggle.textContent = 'Bắt đầu ghi âm';
      recordStatus.textContent = '';
    };
    recordToggle.onclick = () => recordingSession ? stopRecording(recordingSession) : startRecording();
  } else {
    recordStatus.textContent = 'Mở trang bằng Chrome trên máy tính để ghi âm.';
  }
  window.addEventListener('pagehide', () => {
    if (recordingSession) endRecording(recordingSession, 'Đã dừng ghi âm.');
  });
}

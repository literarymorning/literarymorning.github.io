/* 곡 재기를 빠르게: 곡 전체를 풀지 않고, 빠르기를 재는 대목(앞 15% 또는 30초 뒤부터 약 1분)만 잘라 푼다.
   mp3·aac(ADTS)는 가운데를 그대로 잘라도 풀리고, flac·wav·ogg는 앞머리(형식 정보)를 붙여서 푼다.
   m4a처럼 잘라서는 풀리지 않는 형식이나, 자르기가 실패하면 예전처럼 곡 전체를 푼다.
   Clip.read(file) → {x: Float32Array(모노), sr, dur(곡 전체 길이, 초), clip(잘라 풀었는지), head(앞 512KB, 태그 읽기용)} */
(function (g) {
  'use strict';
  const SR = 11025, LEN = 64, HEAD = 1 << 19;
  const from = dur => Math.min(dur * 0.15, 30);           // tempo.js analyze가 건너뛰는 앞부분과 같게

  const extOf = name => ((name || '').match(/\.([^.\/]+)$/) || [])[1]?.toLowerCase() || '';
  const u32 = (b, p) => (b[p] | b[p + 1] << 8 | b[p + 2] << 16 | b[p + 3] << 24) >>> 0;
  const u16 = (b, p) => b[p] | b[p + 1] << 8;
  const tag4 = (b, p) => String.fromCharCode(b[p], b[p + 1], b[p + 2], b[p + 3]);
  const synch = (b, p) => (b[p] & 127) << 21 | (b[p + 1] & 127) << 14 | (b[p + 2] & 127) << 7 | (b[p + 3] & 127);

  function decode(buf) {
    const AC = g.OfflineAudioContext || g.webkitOfflineAudioContext;
    return new AC(1, 2, SR).decodeAudioData(buf);
  }
  function mediaDur(file) {        // <audio>가 머리만 읽고 알려 주는 길이
    return new Promise(res => {
      let done = false;
      const a = document.createElement('audio'), url = URL.createObjectURL(file);
      const end = d => {
        if (done) return; done = true;
        URL.revokeObjectURL(url); a.removeAttribute('src'); try { a.load(); } catch (e) {}
        res(isFinite(d) && d > 0 ? d : 0);
      };
      a.preload = 'metadata';
      a.onloadedmetadata = () => end(a.duration);
      a.onerror = () => end(0);
      setTimeout(() => end(0), 6000);
      a.src = url;
    });
  }
  function join(a, b) { const o = new Uint8Array(a.length + b.length); o.set(a); o.set(b, a.length); return o.buffer; }

  // mp3·aac(ADTS): 앞의 ID3 태그를 빼고 소리 부분의 바이트 비율로 자른다
  async function rawPart(file, h, dur) {
    let start = 0;
    if (h[0] === 73 && h[1] === 68 && h[2] === 51) start = 10 + synch(h, 6) + (h[5] & 16 ? 10 : 0);
    const bps = (file.size - start) / dur, off = start + Math.floor(from(dur) * bps);
    return file.slice(off, Math.min(file.size, off + Math.ceil(LEN * bps) + 8192)).arrayBuffer();
  }
  // flac: 'fLaC' + STREAMINFO 한 블록(마지막 표시) + 가운데
  async function flacPart(file, h) {
    if (tag4(h, 0) !== 'fLaC' || (h[4] & 127) !== 0) return null;
    const si = h.subarray(8, 42);
    const rate = si[10] << 12 | si[11] << 4 | si[12] >> 4;
    const total = (si[13] & 15) * 4294967296 + ((si[14] << 24 | si[15] << 16 | si[16] << 8 | si[17]) >>> 0);
    let p = 4;
    for (;;) {
      if (p + 4 > h.length) return null;
      const last = h[p] & 128, len = h[p + 1] << 16 | h[p + 2] << 8 | h[p + 3];
      p += 4 + len;
      if (last) break;
    }
    if (!rate || !total) return null;
    const dur = total / rate;
    if (dur <= LEN + 20) return {dur};
    const bps = (file.size - p) / dur, off = p + Math.floor(from(dur) * bps);
    const head = new Uint8Array(42); head.set([102, 76, 97, 67, 128, 0, 0, 34]); head.set(si, 8);
    const body = new Uint8Array(await file.slice(off, off + Math.ceil(LEN * bps) + 16384).arrayBuffer());
    return {dur, buf: join(head, body)};
  }
  // wav: 앞머리의 크기 칸을 고쳐 붙이고, 표본 경계에 맞춰 자른다
  async function wavPart(file, h) {
    if (tag4(h, 0) !== 'RIFF' || tag4(h, 8) !== 'WAVE') return null;
    let p = 12, rate = 0, align = 0;
    while (p + 8 <= h.length) {
      const id = tag4(h, p), size = u32(h, p + 4);
      if (id === 'fmt ') { rate = u32(h, p + 16); align = u16(h, p + 20); }
      if (id === 'data') {
        if (!rate || !align) return null;
        const start = p + 8, dataSize = Math.min(size, file.size - start), dur = dataSize / rate;
        if (dur <= LEN + 20) return {dur};
        const off = start + Math.floor(from(dur) * rate / align) * align, len = Math.floor(LEN * rate / align) * align;
        const head = h.slice(0, start), v = new DataView(head.buffer);
        v.setUint32(4, start - 8 + len, true); v.setUint32(start - 4, len, true);
        const body = new Uint8Array(await file.slice(off, off + len).arrayBuffer());
        return {dur, buf: join(head, body)};
      }
      p += 8 + size + (size & 1);
    }
    return null;
  }
  // ogg(vorbis·opus): 머리 페이지(granule 0 또는 -1)를 붙이고, 가운데의 다음 페이지부터
  async function oggPart(file, h, dur) {
    let p = 0;
    while (p + 27 <= h.length && tag4(h, p) === 'OggS') {
      let gz = true, gf = true;
      for (let i = 6; i < 14; i++) { if (h[p + i] !== 0) gz = false; if (h[p + i] !== 255) gf = false; }
      if (!gz && !gf) break;
      const n = h[p + 26];
      if (p + 27 + n > h.length) return null;
      let body = 0;
      for (let i = 0; i < n; i++) body += h[p + 27 + i];
      p += 27 + n + body;
    }
    if (p < 28 || p + 27 > h.length || tag4(h, p) !== 'OggS') return null;
    const bps = (file.size - p) / dur, off = p + Math.floor(from(dur) * bps);
    const chunk = new Uint8Array(await file.slice(off, off + Math.ceil(LEN * bps) + 65536).arrayBuffer());
    let q = 0;
    while (q + 4 < chunk.length && !(chunk[q] === 79 && chunk[q + 1] === 103 && chunk[q + 2] === 103 && chunk[q + 3] === 83)) q++;
    if (q + 4 >= chunk.length) return null;
    return join(h.subarray(0, p), chunk.subarray(q));
  }

  async function clipOf(file, h) {
    const ext = extOf(file.name);
    if (ext === 'flac') return flacPart(file, h);
    if (ext === 'wav') return wavPart(file, h);
    if (ext === 'mp3' || ext === 'aac' || ext === 'ogg' || ext === 'oga' || ext === 'opus') {
      const dur = await mediaDur(file);
      if (!dur) return null;
      if (dur <= LEN + 20) return {dur};
      return {dur, buf: ext === 'mp3' || ext === 'aac' ? await rawPart(file, h, dur) : await oggPart(file, h, dur)};
    }
    return null;                    // m4a 등: 통째로
  }

  async function read(file) {
    const h = new Uint8Array(await file.slice(0, Math.min(file.size, HEAD)).arrayBuffer());
    try {
      const c = await clipOf(file, h);
      if (c && c.buf) {
        const ab = await decode(c.buf);
        if (ab.duration > 20) return {x: ab.getChannelData(0), sr: ab.sampleRate, dur: c.dur, clip: true, head: h};
      }
    } catch (err) {}
    const ab = await decode(await file.arrayBuffer());
    return {x: ab.getChannelData(0), sr: ab.sampleRate, dur: ab.duration, clip: false, head: h};
  }

  g.Clip = {read, LEN};
})(window);

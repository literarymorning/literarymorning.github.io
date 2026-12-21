/* 곡의 빠르기(BPM)·소리 크기·밀도를 재는 작은 도구.
   브라우저에서는 window.Tempo, Node에서는 globalThis.Tempo 로 쓴다.
   입력: 모노 Float32Array, 표본율 sr (11025 권장) */
(function (g) {
  'use strict';

  // 제자리 radix-2 FFT (re, im 길이는 2의 거듭제곱). 자리 바꿈표와 회전 인자는 길이마다 한 번만 만든다
  const tables = {};
  function tableOf(n) {
    if (tables[n]) return tables[n];
    const rev = new Uint32Array(n), cos = new Float64Array(n / 2), sin = new Float64Array(n / 2);
    for (let i = 1, j = 0; i < n; i++) {
      let bit = n >> 1;
      for (; j & bit; bit >>= 1) j ^= bit;
      j ^= bit;
      rev[i] = j;
    }
    for (let k = 0; k < n / 2; k++) { cos[k] = Math.cos(-2 * Math.PI * k / n); sin[k] = Math.sin(-2 * Math.PI * k / n); }
    return (tables[n] = { rev, cos, sin });
  }
  function fft(re, im) {
    const n = re.length, { rev, cos, sin } = tableOf(n);
    for (let i = 1; i < n; i++) {
      const j = rev[i];
      if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; }
    }
    for (let len = 2; len <= n; len <<= 1) {
      const half = len >> 1, step = n / len;
      for (let i = 0; i < n; i += len) {
        for (let k = 0, w = 0; k < half; k++, w += step) {
          const a = i + k, b = a + half, cr = cos[w], ci = sin[w];
          const xr = re[b] * cr - im[b] * ci, xi = re[b] * ci + im[b] * cr;
          re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi;
        }
      }
    }
  }

  // 소리가 새로 시작되는 세기(스펙트럼 변화량)를 프레임마다
  function onsetEnvelope(x, sr) {
    const N = 1024, H = 128, bins = N / 2;
    const frames = Math.max(0, Math.floor((x.length - N) / H));
    const win = new Float32Array(N);
    for (let i = 0; i < N; i++) win[i] = 0.5 - 0.5 * Math.cos(2 * Math.PI * i / N);
    const re = new Float64Array(N), im = new Float64Array(N);
    let prev = new Float32Array(bins), cur = new Float32Array(bins);
    const env = new Float32Array(frames);
    const kMax = Math.min(bins, Math.floor(8000 / (sr / N)));
    // 실수 프레임 둘을 복소수 FFT 한 번에(앞 프레임은 실수부, 다음 프레임은 허수부에 넣고 대칭으로 갈라냄)
    const mag = [new Float64Array(bins), new Float64Array(bins)];
    for (let f = 0; f < frames; f += 2) {
      const o = f * H, two = f + 1 < frames;
      for (let i = 0; i < N; i++) { re[i] = x[o + i] * win[i]; im[i] = two ? x[o + H + i] * win[i] : 0; }
      fft(re, im);
      for (let k = 1; k < kMax; k++) {
        const xr = re[k], xi = im[k], yr = re[N - k], yi = im[N - k];
        const ar = xr + yr, ai = xi - yi, br = xr - yr, bi = xi + yi;
        mag[0][k] = 0.5 * Math.sqrt(ar * ar + ai * ai);
        mag[1][k] = 0.5 * Math.sqrt(br * br + bi * bi);
      }
      for (let q = 0; q < (two ? 2 : 1); q++) {
        const ff = f + q, mq = mag[q];
        let s = 0;
        for (let k = 1; k < kMax; k++) {
          const m = Math.log1p(100 * mq[k]);
          cur[k] = m;
          const d = m - prev[k];
          if (d > 0 && ff > 0) s += d;
        }
        env[ff] = s;
        const t = prev; prev = cur; cur = t;
      }
    }
    // 느린 흐름(0.4초 평균)을 빼서 '튀는' 부분만 남김
    const w = Math.round(0.4 * sr / H), out = new Float32Array(frames);
    let acc = 0;
    for (let f = 0; f < frames; f++) {
      acc += env[f];
      if (f >= w) acc -= env[f - w];
      const mean = acc / Math.min(f + 1, w);
      out[f] = Math.max(0, env[f] - mean);
    }
    return { env: out, fr: sr / H };
  }

  function autocorr(e, maxLag) {
    const n = e.length, ac = new Float64Array(maxLag + 1);
    let mean = 0;
    for (let i = 0; i < n; i++) mean += e[i];
    mean /= n || 1;
    for (let L = 0; L <= maxLag; L++) {
      let s = 0;
      for (let i = 0; i + L < n; i++) s += (e[i] - mean) * (e[i + L] - mean);
      ac[L] = s / (n - L);
    }
    const z = ac[0] || 1;
    for (let L = 0; L <= maxLag; L++) ac[L] /= z;
    return ac;
  }

  function acAt(ac, lag) {        // 소수 지연값은 선형 보간
    const i = Math.floor(lag), f = lag - i;
    if (i + 1 >= ac.length) return 0;
    return ac[i] * (1 - f) + ac[i + 1] * f;
  }

  // 한 박 길이 L에 대한 점수: 그 박이 2배·4배 길이에서도 되풀이되는지 함께 봄
  function beatScore(ac, L) {
    return acAt(ac, L) + 0.5 * acAt(ac, 2 * L) + 0.25 * acAt(ac, 4 * L);
  }

  function analyze(x, sr, opt) {
    // 앞 15%(최대 30초)는 건너뛰고 최대 60초만 본다. 이미 그 대목만 잘라 온 소리(opt.clip)면 건너뛰지 않는다
    const skip = opt && opt.clip ? 0 : Math.min(Math.floor(x.length * 0.15), 30 * sr);
    const seg = x.subarray(skip, Math.min(x.length, skip + 60 * sr));

    let sq = 0, peak = 0;
    for (let i = 0; i < seg.length; i++) { const v = seg[i]; sq += v * v; if (Math.abs(v) > peak) peak = Math.abs(v); }
    const rmsDb = 10 * Math.log10(sq / (seg.length || 1) + 1e-12);

    const { env, fr } = onsetEnvelope(seg, sr);
    const minBpm = 50, maxBpm = 190;
    const maxLag = Math.ceil(4 * 60 * fr / minBpm) + 2;
    const ac = autocorr(env, Math.min(maxLag, env.length - 2));

    let best = 0, bestBpm = 0;
    const scores = [];
    for (let bpm = minBpm; bpm <= maxBpm; bpm += 0.5) {
      const L = 60 * fr / bpm;
      // 사람이 박을 느끼기 쉬운 100 BPM 언저리를 조금 더 믿는다 (로그 정규 분포)
      const prior = Math.exp(-0.5 * Math.pow(Math.log2(bpm / 100) / 1.0, 2));
      const s = beatScore(ac, L) * prior;
      scores.push([bpm, s]);
      if (s > best) { best = s; bestBpm = bpm; }
    }
    const sAt = b => { const r = scores.find(p => Math.abs(p[0] - b) < 0.26); return r ? r[1] : 0; };
    // 밀도: 1초에 튀는 소리가 몇 번인지 (악기가 꽉 찼는지 가늠)
    let thr = 0;
    for (let i = 0; i < env.length; i++) thr += env[i];
    thr = 1.5 * thr / (env.length || 1);
    let peaks = 0;
    for (let i = 1; i < env.length - 1; i++) if (env[i] > thr && env[i] >= env[i - 1] && env[i] > env[i + 1]) peaks++;
    const density = peaks / (env.length / fr || 1);

    // 두 배·절반 후보와 견줌. 성긴 곡이 두 배로 잡혔을 때만 절반으로 (꽉 찬 댄스곡은 그대로)
    let bpm = bestBpm, octave = '';
    const L0 = 60 * fr / bpm, odd = acAt(ac, L0), even = acAt(ac, 2 * L0);
    // 한 박 건너 한 번씩만 센 소리가 오면(짝수 박이 홀수 박보다 뚜렷이 강하면) 실제 박은 절반
    if (bpm > 125 && even > 1.25 * odd && sAt(Math.round(bpm) / 2) > 0.8 * best) { bpm = bpm / 2; octave = 'half'; }
    else if (bpm < 62 && sAt(Math.round(bpm * 2)) > 0.8 * best) { bpm = bpm * 2; octave = 'double'; }

    const confidence = Math.max(0, Math.min(1, best / 0.6));
    return { bpm: Math.round(bpm), rmsDb, peak, density, confidence, octave, odd, even, raw: bestBpm };
  }

  // 사람이 느끼는 빠르기 분류
  function feel(r) {
    if (r.bpm < 80) return 'slow';
    if (r.bpm <= 110) return r.density > 6.5 ? 'busy-mid' : 'mid';
    return 'fast';
  }

  g.Tempo = { analyze, feel };
})(typeof window !== 'undefined' ? window : globalThis);

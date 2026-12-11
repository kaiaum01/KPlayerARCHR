/* Unified SDL2 audio subsystem probing, libVLC amem audio output bridge,
 * native WAV chime playback (for pre-launch ARCH R intro), and non-blocking
 * FFmpeg PCM rescue when bundled libVLC lacks external codecs on Arch R. */
#ifndef KPLAYER_PCM_AUDIO_H
#define KPLAYER_PCM_AUDIO_H

extern char **environ;

static pthread_mutex_t kp_amem_mutex = PTHREAD_MUTEX_INITIALIZER;
static SDL_AudioDeviceID kp_amem_dev = 0;
static bool kp_amem_active = false;
static bool kp_amem_paused = false;
static bool kp_amem_muted = false;
static int kp_amem_volume_pct = 100;
static unsigned kp_amem_rate = 44100;
static unsigned kp_amem_channels = 2;
static _Atomic uint64_t kp_amem_frames_total = 0;
static uint32_t kp_amem_last_tick = 0;

static bool kp_audio_subsys_ok = false;
static char kp_audio_driver_active[32] = "auto";
static SDL_AudioDeviceID kp_intro_dev = 0;

static void kp_audio_record_driver(const char *fallback_name) {
  const char *cur = (p_SDL_GetCurrentAudioDriver) ? SDL_GetCurrentAudioDriver() : NULL;
  const char *name = (cur && cur[0]) ? cur : (fallback_name && fallback_name[0] ? fallback_name : "auto");
  snprintf(kp_audio_driver_active, sizeof(kp_audio_driver_active), "%.31s", name);
}

static bool kp_audio_ensure_subsys(void) {
  if (kp_audio_subsys_ok) return true;
  if (!p_SDL_InitSubSystem) return false;

  const char *preset = getenv("SDL_AUDIODRIVER");
  if (preset && preset[0]) {
    if (SDL_InitSubSystem(SDL_INIT_AUDIO) == 0) {
      kp_audio_subsys_ok = true;
      kp_audio_record_driver(preset);
      return true;
    }
    if (!strcmp(preset, "dummy")) return false;
  } else {
    if (SDL_InitSubSystem(SDL_INIT_AUDIO) == 0) {
      kp_audio_subsys_ok = true;
      kp_audio_record_driver(NULL);
      return true;
    }
  }

  /* Fallback probe order for Arch R (PipeWire native -> PulseAudio compat -> ALSA) */
  static const char *const probes[] = {"pipewire", "pulseaudio", "alsa", "dsp", NULL};
  for (int i = 0; i < (int)(sizeof(probes) / sizeof(probes[0])); i++) {
    const char *drv = probes[i];
    if (preset && drv && !strcmp(preset, drv)) continue;
    if (p_SDL_AudioInit) {
      if (SDL_AudioInit(drv) == 0) {
        kp_audio_subsys_ok = true;
        kp_audio_record_driver(drv);
        return true;
      }
    } else {
      if (drv) setenv("SDL_AUDIODRIVER", drv, 1);
      else unsetenv("SDL_AUDIODRIVER");
      if (SDL_InitSubSystem(SDL_INIT_AUDIO) == 0) {
        kp_audio_subsys_ok = true;
        kp_audio_record_driver(drv);
        return true;
      }
    }
  }
  return false;
}

static bool kp_amem_open_rate_locked(unsigned req_rate, unsigned req_channels) {
  unsigned r = (req_rate >= 8000 && req_rate <= 96000) ? req_rate : 44100u;
  unsigned c = (req_channels == 1) ? 1u : 2u;
  if (kp_amem_dev != 0) {
    if (kp_amem_rate == r && kp_amem_channels == c) {
      if (kp_amem_paused && p_SDL_PauseAudioDevice) {
        kp_amem_paused = false;
        SDL_PauseAudioDevice(kp_amem_dev, 0);
      }
      return true;
    }
    if (p_SDL_PauseAudioDevice) SDL_PauseAudioDevice(kp_amem_dev, 1);
    if (p_SDL_ClearQueuedAudio) SDL_ClearQueuedAudio(kp_amem_dev);
    if (p_SDL_CloseAudioDevice) SDL_CloseAudioDevice(kp_amem_dev);
    kp_amem_dev = 0;
  }
  if (!p_SDL_OpenAudioDevice || !p_SDL_QueueAudio ||
      !p_SDL_PauseAudioDevice || !p_SDL_CloseAudioDevice)
    return false;
  if (!kp_audio_ensure_subsys()) return false;

  const unsigned rate_candidates[3] = {r, 48000u, 44100u};
  for (int i = 0; i < 3; i++) {
    unsigned cand = rate_candidates[i];
    if (i > 0 && cand == r) continue;
    SDL_AudioSpec want, have;
    memset(&want, 0, sizeof(want));
    memset(&have, 0, sizeof(have));
    want.freq = (int)cand;
    want.format = AUDIO_S16SYS;
    want.channels = (Uint8)c;
    want.samples = 1024;
    kp_amem_dev = SDL_OpenAudioDevice(NULL, 0, &want, &have, 0);
    if (kp_amem_dev != 0) {
      kp_amem_rate = have.freq > 0 ? (unsigned)have.freq : cand;
      kp_amem_channels = have.channels > 0 ? (unsigned)have.channels : c;
      kp_amem_paused = false;
      SDL_PauseAudioDevice(kp_amem_dev, 0);
      return true;
    }
  }
  return false;
}

static void kp_amem_open_locked(void) {
  (void)kp_amem_open_rate_locked(kp_amem_rate ? kp_amem_rate : 44100u,
                                 kp_amem_channels ? kp_amem_channels : 2u);
}

static void kp_amem_reset_counters(void) {
  pthread_mutex_lock(&kp_amem_mutex);
  kp_amem_frames_total = 0;
  kp_amem_last_tick = 0;
  kp_amem_paused = false;
  pthread_mutex_unlock(&kp_amem_mutex);
}

static int kp_amem_setup(void **data, char *format, unsigned *rate, unsigned *channels) {
  (void)data;
  if (!format || !rate || !channels) return -1;
  memcpy(format, "S16N", 4);
  unsigned req_rate = (*rate >= 8000 && *rate <= 96000) ? *rate : 44100u;
  unsigned req_ch = (*channels == 1) ? 1u : 2u;
  pthread_mutex_lock(&kp_amem_mutex);
  bool ok = kp_amem_open_rate_locked(req_rate, req_ch);
  unsigned actual_rate = kp_amem_rate;
  unsigned actual_ch = kp_amem_channels;
  pthread_mutex_unlock(&kp_amem_mutex);
  if (!ok) return -1;
  *rate = actual_rate;
  *channels = actual_ch;
  return 0;
}

static void kp_amem_cleanup(void *data) {
  (void)data;
  pthread_mutex_lock(&kp_amem_mutex);
  if (kp_amem_dev != 0 && p_SDL_ClearQueuedAudio)
    SDL_ClearQueuedAudio(kp_amem_dev);
  pthread_mutex_unlock(&kp_amem_mutex);
}

static void kp_amem_set_volume_cb(void *data, float volume, bool mute) {
  (void)data;
  pthread_mutex_lock(&kp_amem_mutex);
  int pct = (int)lroundf(volume * 100.0f);
  if (pct < 0) pct = 0;
  if (pct > 150) pct = 150;
  kp_amem_volume_pct = pct;
  kp_amem_muted = mute;
  pthread_mutex_unlock(&kp_amem_mutex);
}

static void kp_amem_play(void *data, const void *samples, unsigned count, int64_t pts) {
  (void)data;
  (void)pts;
  if (!samples || count == 0) return;
  pthread_mutex_lock(&kp_amem_mutex);
  kp_amem_open_locked();
  if (kp_amem_dev != 0 && p_SDL_QueueAudio) {
    if (kp_amem_paused && p_SDL_PauseAudioDevice) {
      kp_amem_paused = false;
      SDL_PauseAudioDevice(kp_amem_dev, 0);
    }
    unsigned ch = kp_amem_channels ? kp_amem_channels : 2u;
    Uint32 max_queue = (Uint32)(kp_amem_rate * ch * (unsigned)sizeof(int16_t) * 2u);
    if (!p_SDL_GetQueuedAudioSize || SDL_GetQueuedAudioSize(kp_amem_dev) <= max_queue) {
      size_t sample_cnt = (size_t)count * ch;
      Uint32 bytes = (Uint32)(sample_cnt * sizeof(int16_t));
      if (kp_amem_muted || kp_amem_volume_pct == 0) {
        int16_t silence[2048];
        memset(silence, 0, sizeof(silence));
        size_t rem = sample_cnt;
        while (rem > 0) {
          size_t chunk = rem > 2048 ? 2048 : rem;
          (void)SDL_QueueAudio(kp_amem_dev, silence, (Uint32)(chunk * sizeof(int16_t)));
          rem -= chunk;
        }
      } else if (kp_amem_volume_pct != 100) {
        int16_t scaled[2048];
        const int16_t *in = (const int16_t *)samples;
        int vol = kp_amem_volume_pct;
        size_t pos = 0;
        while (pos < sample_cnt) {
          size_t chunk = (sample_cnt - pos) > 2048 ? 2048 : (sample_cnt - pos);
          for (size_t i = 0; i < chunk; i++) {
            int32_t v = ((int32_t)in[pos + i] * vol) / 100;
            if (v > 32767) v = 32767;
            if (v < -32768) v = -32768;
            scaled[i] = (int16_t)v;
          }
          (void)SDL_QueueAudio(kp_amem_dev, scaled, (Uint32)(chunk * sizeof(int16_t)));
          pos += chunk;
        }
      } else {
        (void)SDL_QueueAudio(kp_amem_dev, samples, bytes);
      }
    }
    kp_amem_frames_total += count;
    kp_amem_last_tick = p_SDL_GetTicks ? SDL_GetTicks() : 0u;
  }
  pthread_mutex_unlock(&kp_amem_mutex);
}

static void kp_amem_pause(void *data, int64_t pts) {
  (void)data;
  (void)pts;
  pthread_mutex_lock(&kp_amem_mutex);
  kp_amem_paused = true;
  if (kp_amem_dev != 0 && p_SDL_PauseAudioDevice)
    SDL_PauseAudioDevice(kp_amem_dev, 1);
  pthread_mutex_unlock(&kp_amem_mutex);
}

static void kp_amem_resume(void *data, int64_t pts) {
  (void)data;
  (void)pts;
  pthread_mutex_lock(&kp_amem_mutex);
  kp_amem_paused = false;
  if (kp_amem_dev != 0 && p_SDL_PauseAudioDevice)
    SDL_PauseAudioDevice(kp_amem_dev, 0);
  pthread_mutex_unlock(&kp_amem_mutex);
}

static void kp_amem_flush(void *data, int64_t pts) {
  (void)data;
  (void)pts;
  pthread_mutex_lock(&kp_amem_mutex);
  if (kp_amem_dev != 0 && p_SDL_ClearQueuedAudio)
    SDL_ClearQueuedAudio(kp_amem_dev);
  pthread_mutex_unlock(&kp_amem_mutex);
}

static void kp_amem_drain(void *data) {
  (void)data;
}

static void kp_amem_release_device(void) {
  pthread_mutex_lock(&kp_amem_mutex);
  if (kp_amem_dev != 0) {
    if (p_SDL_PauseAudioDevice) SDL_PauseAudioDevice(kp_amem_dev, 1);
    if (p_SDL_ClearQueuedAudio) SDL_ClearQueuedAudio(kp_amem_dev);
    if (p_SDL_CloseAudioDevice) SDL_CloseAudioDevice(kp_amem_dev);
    kp_amem_dev = 0;
  }
  kp_amem_paused = false;
  pthread_mutex_unlock(&kp_amem_mutex);
}

static void kp_amem_shutdown(void) {
  kp_amem_release_device();
  pthread_mutex_lock(&kp_amem_mutex);
  kp_amem_active = false;
  pthread_mutex_unlock(&kp_amem_mutex);
}

/* ==================== WAV Chime Player for ARCH R Intro ==================== */
static uint32_t kp_le32(const unsigned char *p) {
  return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
static uint16_t kp_le16(const unsigned char *p) {
  return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static bool kp_parse_wav_s16_stereo(const unsigned char *buf, size_t len,
                                    int16_t **out_pcm, size_t *out_frames,
                                    unsigned *out_rate) {
  if (!buf || len < 44 || memcmp(buf, "RIFF", 4) || memcmp(buf + 8, "WAVE", 4))
    return false;
  uint16_t audio_fmt = 0, ch = 0, bits = 0;
  uint32_t rate = 0;
  const unsigned char *pcm_ptr = NULL;
  size_t pcm_bytes = 0;
  size_t pos = 12;
  while (pos + 8 <= len) {
    uint32_t csz = kp_le32(buf + pos + 4);
    const unsigned char *cdata = buf + pos + 8;
    if (pos + 8 + csz > len) break;
    if (!memcmp(buf + pos, "fmt ", 4) && csz >= 16) {
      audio_fmt = kp_le16(cdata);
      ch = kp_le16(cdata + 2);
      rate = kp_le32(cdata + 4);
      bits = kp_le16(cdata + 14);
    } else if (!memcmp(buf + pos, "data", 4)) {
      pcm_ptr = cdata;
      pcm_bytes = csz;
    }
    pos += 8 + csz + (csz & 1u);
  }
  if (audio_fmt != 1 || (ch != 1 && ch != 2) || (bits != 8 && bits != 16) ||
      rate < 8000 || rate > 96000 || !pcm_ptr || pcm_bytes < (size_t)ch * (bits / 8))
    return false;
  size_t frame_bytes = (size_t)ch * (bits / 8);
  size_t frames = pcm_bytes / frame_bytes;
  if (frames == 0 || frames > 44100u * 30u) return false;
  int16_t *pcm = malloc(frames * 2 * sizeof(int16_t));
  if (!pcm) return false;
  for (size_t i = 0; i < frames; i++) {
    const unsigned char *fp = pcm_ptr + i * frame_bytes;
    int16_t l = 0, r = 0;
    if (bits == 16) {
      l = (int16_t)kp_le16(fp);
      r = (ch == 2) ? (int16_t)kp_le16(fp + 2) : l;
    } else {
      l = (int16_t)(((int)fp[0] - 128) << 8);
      r = (ch == 2) ? (int16_t)(((int)fp[1] - 128) << 8) : l;
    }
    pcm[i * 2] = l;
    pcm[i * 2 + 1] = r;
  }
  *out_pcm = pcm;
  *out_frames = frames;
  *out_rate = (unsigned)rate;
  return true;
}

static void kp_stop_intro_audio(void) {
  if (kp_intro_dev != 0) {
    if (p_SDL_PauseAudioDevice) SDL_PauseAudioDevice(kp_intro_dev, 1);
    if (p_SDL_ClearQueuedAudio) SDL_ClearQueuedAudio(kp_intro_dev);
    if (p_SDL_CloseAudioDevice) SDL_CloseAudioDevice(kp_intro_dev);
    kp_intro_dev = 0;
  }
}

static bool kp_start_intro_wav(const char *path) {
  if (!path || !p_SDL_OpenAudioDevice || !p_SDL_QueueAudio ||
      !p_SDL_PauseAudioDevice || !p_SDL_CloseAudioDevice)
    return false;
  if (!kp_audio_ensure_subsys()) return false;
  FILE *f = fopen(path, "rb");
  if (!f) return false;
  fseek(f, 0, SEEK_END);
  long sz = ftell(f);
  rewind(f);
  if (sz <= 44 || sz > 8 * 1024 * 1024) {
    fclose(f);
    return false;
  }
  unsigned char *raw = malloc((size_t)sz);
  if (!raw) {
    fclose(f);
    return false;
  }
  bool rd_ok = fread(raw, 1, (size_t)sz, f) == (size_t)sz;
  fclose(f);
  int16_t *pcm = NULL;
  size_t frames = 0;
  unsigned rate = 0;
  bool parsed = rd_ok && kp_parse_wav_s16_stereo(raw, (size_t)sz, &pcm, &frames, &rate);
  free(raw);
  if (!parsed) return false;

  kp_stop_intro_audio();
  SDL_AudioSpec want, have;
  memset(&want, 0, sizeof(want));
  want.freq = (int)rate;
  want.format = AUDIO_S16SYS;
  want.channels = 2;
  want.samples = 1024;
  kp_intro_dev = SDL_OpenAudioDevice(NULL, 0, &want, &have, 0);
  if (kp_intro_dev == 0) {
    free(pcm);
    return false;
  }
  SDL_QueueAudio(kp_intro_dev, pcm, (Uint32)(frames * 2 * sizeof(int16_t)));
  SDL_PauseAudioDevice(kp_intro_dev, 0);
  free(pcm);
  return true;
}

/* ==================== FFmpeg PCM Fallback Bridge ==================== */
static pthread_mutex_t kp_ff_mutex = PTHREAD_MUTEX_INITIALIZER;
static pthread_t kp_ff_thread;
static bool kp_ff_thread_running = false;
static atomic_bool kp_ff_active = false;
static atomic_bool kp_ff_stop_req = false;
static atomic_bool kp_ff_paused = false;
static atomic_bool kp_ff_ended = false;
static pid_t kp_ff_pid = -1;
static char kp_ff_uri[PATH_MAX];
static long long kp_ff_base_ms = 0;
static _Atomic uint64_t kp_ff_samples_played = 0;
static char kp_ff_bin[PATH_MAX] = "";
static bool kp_ff_bin_probed = false;

static const char *kp_find_ffmpeg_bin(void) {
  if (kp_ff_bin_probed) return kp_ff_bin[0] ? kp_ff_bin : NULL;
  kp_ff_bin_probed = true;
  const char *cands[] = {"./ffmpeg", "/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/bin/ffmpeg"};
  for (int i = 0; i < 4; i++) {
    if (access(cands[i], X_OK) == 0) {
      snprintf(kp_ff_bin, sizeof(kp_ff_bin), "%s", cands[i]);
      return kp_ff_bin;
    }
  }
  const char *path_env = getenv("PATH");
  if (path_env) {
    char copy[2048];
    snprintf(copy, sizeof(copy), "%.2047s", path_env);
    char *save = NULL;
    for (char *tok = strtok_r(copy, ":", &save); tok; tok = strtok_r(NULL, ":", &save)) {
      char full[PATH_MAX];
      snprintf(full, sizeof(full), "%.900s/ffmpeg", tok);
      if (access(full, X_OK) == 0) {
        snprintf(kp_ff_bin, sizeof(kp_ff_bin), "%s", full);
        return kp_ff_bin;
      }
    }
  }
  return NULL;
}

static bool kp_vlc_has_audio_decoders(void) {
  const char *vpath = getenv("VLC_PLUGIN_PATH");
  char dir[PATH_MAX];
  if (vpath && vpath[0]) snprintf(dir, sizeof(dir), "%s", vpath);
  else snprintf(dir, sizeof(dir), "./lib/vlc/plugins");
  char p1[PATH_MAX], p2[PATH_MAX], p3[PATH_MAX];
  snprintf(p1, sizeof(p1), "%.900s/codec/libavcodec_plugin.so", dir);
  snprintf(p2, sizeof(p2), "%.900s/codec/libmad_plugin.so", dir);
  snprintf(p3, sizeof(p3), "%.900s/codec/libmpg123_plugin.so", dir);
  return access(p1, F_OK) == 0 || access(p2, F_OK) == 0 || access(p3, F_OK) == 0;
}

static void *kp_ff_worker(void *arg) {
  (void)arg;
  const char *ff = kp_find_ffmpeg_bin();
  if (!ff) {
    kp_ff_ended = true;
    kp_ff_active = false;
    return NULL;
  }

  char ss_buf[32] = "0";
  if (kp_ff_base_ms > 0) {
    snprintf(ss_buf, sizeof(ss_buf), "%.3f", (double)kp_ff_base_ms / 1000.0);
  }
  int pipefd[2];
  if (pipe(pipefd) != 0) {
    kp_ff_ended = true;
    kp_ff_active = false;
    return NULL;
  }

  posix_spawn_file_actions_t fa;
  posix_spawn_file_actions_init(&fa);
  posix_spawn_file_actions_addclose(&fa, pipefd[0]);
  posix_spawn_file_actions_adddup2(&fa, pipefd[1], STDOUT_FILENO);
  posix_spawn_file_actions_addclose(&fa, pipefd[1]);

  pid_t child = -1;
  int rc = -1;
  if (kp_ff_base_ms > 0) {
    char *const argv[] = {(char *)ff, "-nostdin", "-loglevel", "error",
                          "-ss", ss_buf, "-i", kp_ff_uri,
                          "-vn", "-f", "s16le", "-ac", "2", "-ar", "44100",
                          "pipe:1", NULL};
    rc = posix_spawnp(&child, ff, &fa, NULL, argv, environ);
  } else if (!strncmp(kp_ff_uri, "https://", 8) || !strncmp(kp_ff_uri, "http://", 7)) {
    char *const argv[] = {(char *)ff, "-nostdin", "-loglevel", "error",
                          "-rw_timeout", "15000000", "-i", kp_ff_uri,
                          "-vn", "-f", "s16le", "-ac", "2", "-ar", "44100",
                          "pipe:1", NULL};
    rc = posix_spawnp(&child, ff, &fa, NULL, argv, environ);
  } else {
    char *const argv[] = {(char *)ff, "-nostdin", "-loglevel", "error",
                          "-i", kp_ff_uri,
                          "-vn", "-f", "s16le", "-ac", "2", "-ar", "44100",
                          "pipe:1", NULL};
    rc = posix_spawnp(&child, ff, &fa, NULL, argv, environ);
  }
  posix_spawn_file_actions_destroy(&fa);
  close(pipefd[1]);
  if (rc != 0 || child <= 0) {
    close(pipefd[0]);
    kp_ff_ended = true;
    kp_ff_active = false;
    return NULL;
  }

  pthread_mutex_lock(&kp_ff_mutex);
  kp_ff_pid = child;
  pthread_mutex_unlock(&kp_ff_mutex);

  pthread_mutex_lock(&kp_amem_mutex);
  kp_amem_open_rate_locked(44100u, 2u);
  pthread_mutex_unlock(&kp_amem_mutex);

  unsigned char chunk[4096];
  size_t carry = 0;
  while (!kp_ff_stop_req) {
    if (kp_ff_paused) {
      if (p_SDL_Delay) SDL_Delay(30);
      continue;
    }
    ssize_t n = read(pipefd[0], chunk + carry, sizeof(chunk) - carry);
    if (n <= 0) {
      if (n < 0 && errno == EINTR) continue;
      break;
    }
    size_t total_b = carry + (size_t)n;
    size_t frames = total_b / 4u;
    size_t used = frames * 4u;
    if (frames > 0) {
      /* Pace cleanly if SDL queue already buffers > 450ms */
      while (!kp_ff_stop_req && !kp_ff_paused && p_SDL_GetQueuedAudioSize && kp_amem_dev != 0) {
        if (SDL_GetQueuedAudioSize(kp_amem_dev) < 44100u * 4u / 2u) break;
        if (p_SDL_Delay) SDL_Delay(20);
      }
      if (kp_ff_stop_req) break;
      kp_amem_play(NULL, chunk, (unsigned)frames, 0);
      kp_ff_samples_played += frames;
    }
    carry = total_b - used;
    if (carry > 0) memmove(chunk, chunk + used, carry);
  }
  close(pipefd[0]);

  pthread_mutex_lock(&kp_ff_mutex);
  pid_t pkill = kp_ff_pid;
  kp_ff_pid = -1;
  pthread_mutex_unlock(&kp_ff_mutex);
  if (pkill > 0) {
    if (kp_ff_stop_req) kill(pkill, SIGTERM);
    int st = 0;
    while (waitpid(pkill, &st, 0) < 0 && errno == EINTR) {}
  }
  if (!kp_ff_stop_req) kp_ff_ended = true;
  kp_ff_active = false;
  return NULL;
}

static void kp_ffmpeg_stop(void) {
  kp_ff_stop_req = true;
  kp_ff_paused = false;
  pthread_mutex_lock(&kp_ff_mutex);
  pid_t pid = kp_ff_pid;
  bool joinable = kp_ff_thread_running;
  pthread_mutex_unlock(&kp_ff_mutex);
  if (pid > 0) kill(pid, SIGTERM);
  if (joinable) {
    pthread_join(kp_ff_thread, NULL);
    pthread_mutex_lock(&kp_ff_mutex);
    kp_ff_thread_running = false;
    pthread_mutex_unlock(&kp_ff_mutex);
  }
  kp_ff_active = false;
  kp_ff_ended = false;
}

static bool kp_ffmpeg_start(const char *uri, long long start_ms) {
  if (!uri || !uri[0] || !kp_find_ffmpeg_bin()) return false;
  kp_ffmpeg_stop();
  snprintf(kp_ff_uri, sizeof(kp_ff_uri), "%s", uri);
  kp_ff_base_ms = start_ms > 0 ? start_ms : 0;
  kp_ff_samples_played = 0;
  kp_ff_stop_req = false;
  kp_ff_paused = false;
  kp_ff_ended = false;
  kp_ff_active = true;
  if (pthread_create(&kp_ff_thread, NULL, kp_ff_worker, NULL) != 0) {
    kp_ff_active = false;
    return false;
  }
  pthread_mutex_lock(&kp_ff_mutex);
  kp_ff_thread_running = true;
  pthread_mutex_unlock(&kp_ff_mutex);
  return true;
}

static void kp_ffmpeg_set_pause(bool p) {
  kp_ff_paused = p;
  if (p) kp_amem_pause(NULL, 0);
  else kp_amem_resume(NULL, 0);
}

static long long kp_ffmpeg_pos_ms(void) {
  return kp_ff_base_ms + (long long)((kp_ff_samples_played * 1000ULL) / 44100ULL);
}

#endif /* KPLAYER_PCM_AUDIO_H */

package local.wallpaper.liuying.twilight;

import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.media.MediaPlayer;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.Surface;

import java.io.IOException;

/** One player per surface. All calls and callbacks run on the main looper. */
final class Playback {
    private static final String TAG = "TwilightPlayback";
    static final float ASPECT = 1440f / 3200f;
    private static final int MAX_RETRIES = 2;
    private final Context app;
    private final boolean wallpaper;
    private final Runnable unavailable;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final Runnable retry = this::start;
    private final Runnable idle = this::release;
    private final Runnable timeout = () -> {
        if (isActive() && !this.rendered) fail("No first frame");
    };
    private MediaPlayer player;
    private Surface screen;
    private boolean active, prepared, playing, rendered;
    private int failures, resumeAt;

    Playback(Context context, boolean wallpaper, Runnable unavailable) {
        app = context.getApplicationContext();
        this.wallpaper = wallpaper;
        this.unavailable = unavailable;
    }

    void attach(Surface surface, int width, int height) {
        if (surface == null || !surface.isValid() || width <= 0 || height <= 0) return;
        if (screen != surface) {
            remember();
            release();
            screen = surface;
            failures = 0;
        }
        start();
    }

    void visible(boolean show) {
        if (active == show) return;
        active = show;
        main.removeCallbacks(idle);
        main.removeCallbacks(retry);
        main.removeCallbacks(timeout);
        if (!show) {
            if (playing && player != null) {
                try { player.pause(); } catch (RuntimeException e) { release(); }
                playing = false;
            }
            if (wallpaper) main.postDelayed(idle, 30000);
        } else {
            failures = 0;
            start();
        }
    }

    boolean isActive() {
        return active && screen != null && screen.isValid();
    }

    void frame() {
        rendered = true;
        main.removeCallbacks(timeout);
    }

    void restart() {
        release();
        failures = 0;
        start();
    }

    int position() {
        if (player != null && prepared) {
            try { return Math.max(0, player.getCurrentPosition()); }
            catch (RuntimeException ignored) { }
        }
        return resumeAt;
    }

    void restore(int position) { resumeAt = Math.max(0, position); }
    private void remember() { resumeAt = position(); }

    private void start() {
        if (!isActive() || playing || failures > MAX_RETRIES) return;
        main.removeCallbacks(retry);
        try {
            if (player == null) {
                MediaPlayer p = new MediaPlayer();
                player = p;
                p.setOnErrorListener((mp, what, extra) -> {
                    if (player == mp) fail("MediaPlayer " + what + "/" + extra);
                    return true;
                });
                p.setOnInfoListener((mp, what, extra) -> {
                    if (mp == player && what == MediaPlayer.MEDIA_INFO_VIDEO_RENDERING_START) {
                        applyCrop(mp);
                        frame();
                    }
                    return false;
                });
                p.setOnVideoSizeChangedListener((mp,width,height) -> {
                    if (mp == player) applyCrop(mp);
                });
                p.setOnPreparedListener(mp -> {
                    if (mp != player) return;
                    prepared = true;
                    applyCrop(mp);
                    if (resumeAt > 0) {
                        try {
                            if (Build.VERSION.SDK_INT >= 26) mp.seekTo(resumeAt, MediaPlayer.SEEK_CLOSEST);
                            else mp.seekTo(resumeAt);
                        } catch (RuntimeException ignored) { }
                        resumeAt = 0;
                    }
                    start();
                });
                p.setOnCompletionListener(mp -> {
                    if (mp == player) {
                        playing = false;
                        start();
                    }
                });
                try (AssetFileDescriptor fd = app.getResources().openRawResourceFd(R.raw.loop)) {
                    p.setDataSource(fd.getFileDescriptor(), fd.getStartOffset(), fd.getLength());
                }
                p.setSurface(screen);
                applyCrop(p);
                p.setVolume(0f, 0f);
                p.setLooping(true);
                p.prepareAsync();
                Log.d(TAG, wallpaper ? "Loading loop in service" : "Loading loop in app");
            } else if (prepared) {
                player.start();
                playing = true;
            }
            if (!rendered) {
                main.removeCallbacks(timeout);
                main.postDelayed(timeout, 8000);
            }
        } catch (IOException | RuntimeException e) {
            fail(e.getClass().getSimpleName());
        }
    }

    // Some Android decoders reset the surface scaling mode during prepare
    // or after the first buffer. A TextureView uses its own matrix instead.
    private void applyCrop(MediaPlayer mp) {
        if (!wallpaper) return;
        try {
            mp.setVideoScalingMode(MediaPlayer.VIDEO_SCALING_MODE_SCALE_TO_FIT_WITH_CROPPING);
        } catch (RuntimeException ignored) { /* retain playback on OEM players */ }
    }

    private void fail(String reason) {
        Log.w(TAG, reason);
        release();
        if (!isActive()) return;
        if (++failures <= MAX_RETRIES) main.postDelayed(retry, 400L * failures);
        else if (unavailable != null) unavailable.run();
    }

    private void release() {
        main.removeCallbacks(idle);
        main.removeCallbacks(retry);
        main.removeCallbacks(timeout);
        MediaPlayer old = player;
        player = null;
        playing = rendered = prepared = false;
        if (old != null) {
            try { old.release(); } catch (RuntimeException ignored) { }
        }
    }

    void detach() {
        remember();
        screen = null;
        release();
    }
}

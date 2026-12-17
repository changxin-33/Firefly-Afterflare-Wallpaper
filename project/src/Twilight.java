package local.wallpaper.liuying.twilight;

import android.service.wallpaper.WallpaperService;
import android.view.SurfaceHolder;

public final class Twilight extends WallpaperService {
    // Only active engines in this process can corroborate shared home/lock assignments.
    // Never persist flags or use previews as evidence that a wallpaper was set.
    private static final java.util.Set<Engine> engines =
        java.util.Collections.newSetFromMap(new java.util.WeakHashMap<Engine,Boolean>());
    static boolean servesBoth() {
        if(android.os.Build.VERSION.SDK_INT<34) return false;
        final int both=android.app.WallpaperManager.FLAG_SYSTEM|android.app.WallpaperManager.FLAG_LOCK;
        for (Engine engine : engines) {
            try {
                if(!engine.isPreview() && engine.getWallpaperFlags()==both &&
                        engine.getDisplayContext().getDisplay().getDisplayId()==android.view.Display.DEFAULT_DISPLAY)
                    return true;
            } catch (RuntimeException | LinkageError unavailable) { }
        }
        return false;
    }
    @Override public Engine onCreateEngine() { return new VideoEngine(); }

    private final class VideoEngine extends Engine {
        private final Playback video = new Playback(Twilight.this, true, null);

        @Override public void onCreate(SurfaceHolder h) {
            super.onCreate(h);
            if (!isPreview()) engines.add(this);
            setOffsetNotificationsEnabled(false);
        }

        @Override public void onSurfaceCreated(SurfaceHolder h) {
            android.graphics.Rect bounds = h.getSurfaceFrame();
            video.attach(h.getSurface(), bounds.width(), bounds.height());
        }

        @Override public void onSurfaceChanged(SurfaceHolder h, int format, int width, int height) {
            video.attach(h.getSurface(), width, height);
        }

        @Override public void onVisibilityChanged(boolean show) { video.visible(show); }
        @Override public void onSurfaceDestroyed(SurfaceHolder h) { video.detach(); }

        @Override public void onDestroy() {
            engines.remove(this);
            video.detach();
            super.onDestroy();
        }
    }
}

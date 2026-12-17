package local.wallpaper.liuying.twilight;

import android.app.WallpaperInfo;
import android.app.WallpaperManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Build;

final class SystemState {
    enum Grant { ALLOWED, DENIED, UNKNOWN }
    enum Screen { OURS, OTHER, UNKNOWN }
    final Grant permission;
    boolean restricted, unsupported;
    Screen home = Screen.UNKNOWN, lock = Screen.UNKNOWN;

    SystemState(Context context, boolean xiaomi) {
        permission = xiaomi ? Xiaomi.readGrant(context) : Grant.UNKNOWN;
        try {
            WallpaperManager wm = WallpaperManager.getInstance(context);
            unsupported = !context.getPackageManager().hasSystemFeature(PackageManager.FEATURE_LIVE_WALLPAPER)
                    || wm == null || !wm.isWallpaperSupported();
            if (unsupported) return;
            restricted = Build.VERSION.SDK_INT >= 24 && !wm.isSetWallpaperAllowed();
            ComponentName target = new ComponentName(context, Twilight.class);
            home = read(wm, target, WallpaperManager.FLAG_SYSTEM);
            lock = read(wm, target, WallpaperManager.FLAG_LOCK);
            if (Build.VERSION.SDK_INT >= 34 && home == Screen.OURS && lock == Screen.UNKNOWN
                    && Twilight.servesBoth() && wm.getWallpaperId(WallpaperManager.FLAG_LOCK) < 0) {
                lock = Screen.OURS;
            }
        } catch (RuntimeException | LinkageError ignored) {
            // An OEM may restrict queries while leaving the system picker available.
        }
    }

    private static Screen read(WallpaperManager wm, ComponentName target, int which) {
        boolean modern=Build.VERSION.SDK_INT>=34;
        if(!modern && which==WallpaperManager.FLAG_LOCK)return Screen.UNKNOWN;
        try {
            WallpaperInfo info=modern?wm.getWallpaperInfo(which):wm.getWallpaperInfo();
            if(info!=null)return target.equals(info.getComponent())?Screen.OURS:Screen.OTHER;
            // A missing lock record may mean inheritance, an image, or unavailable data.
            if(which==WallpaperManager.FLAG_LOCK || (Build.VERSION.SDK_INT>=30 && !modern))
                return Screen.UNKNOWN;
            return Screen.OTHER;
        } catch(RuntimeException | LinkageError unavailable) {return Screen.UNKNOWN;}
    }

    boolean applied(){return home==Screen.OURS || lock==Screen.OURS;}
    boolean blocked(){return permission==Grant.DENIED;}
    boolean confirmed(){return permission==Grant.ALLOWED;}
    int accessText() {
        return confirmed() ? R.string.allowed : blocked() ? R.string.denied : R.string.unknown;
    }
    int wallpaperText() {
        if (unsupported) return R.string.unsupported;
        if (home == Screen.OURS && lock == Screen.OURS) return R.string.both;
        if (home == Screen.OURS) return R.string.home;
        if (lock == Screen.OURS) return R.string.lock;
        if (restricted) return R.string.restricted;
        if (blocked()) return R.string.off;
        if (home == Screen.UNKNOWN) return R.string.unconfirmed;
        return R.string.not_set;
    }
}

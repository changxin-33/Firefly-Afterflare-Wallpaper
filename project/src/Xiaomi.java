package local.wallpaper.liuying.twilight;

import android.app.AppOpsManager;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.Process;
import java.util.Locale;
import local.wallpaper.liuying.twilight.SystemState.Grant;

/** Optional MIUI and HyperOS integration. No special permissions are requested. */
final class Xiaomi {
    private Xiaomi() {}
    static Intent editor(Context context) {
        return new Intent("miui.intent.action.APP_PERM_EDITOR")
                .setPackage("com.miui.securitycenter").putExtra("extra_pkgname", context.getPackageName());
    }

    static boolean matches(Context context) {
        String vendor=(Build.MANUFACTURER+" "+Build.BRAND+" "+Build.DISPLAY+" "+Build.FINGERPRINT)
                .toLowerCase(Locale.ROOT);
        if (vendor.contains("xiaomi") || vendor.contains("redmi") || vendor.contains("poco")
                || vendor.contains("hyperos") || vendor.contains("miui")) return true;
        try {
            android.content.pm.ApplicationInfo app=context.getPackageManager()
                .getApplicationInfo("com.miui.securitycenter",0);
            return (app.flags & android.content.pm.ApplicationInfo.FLAG_SYSTEM)!=0;
        } catch (android.content.pm.PackageManager.NameNotFoundException | RuntimeException missing) {
            return false;
        }
    }

    // 10045 is a vendor operation, not an Android permission or a portable numeric SDK constant.
    static Grant readGrant(Context context) {
        try {
            AppOpsManager ops=context.getSystemService(AppOpsManager.class);
            if (ops==null) return Grant.UNKNOWN;
            String operation="MIUIOP(10045)";
            int mode=Build.VERSION.SDK_INT>=36
                    ? ops.checkOpRawNoThrow(operation,Process.myUid(),context.getPackageName(),null)
                    : Build.VERSION.SDK_INT>=29
                    ? ops.unsafeCheckOpRawNoThrow(operation,Process.myUid(),context.getPackageName())
                    : ops.checkOpNoThrow(operation,Process.myUid(),context.getPackageName());
            if(mode==AppOpsManager.MODE_ALLOWED) return Grant.ALLOWED;
            if(mode==AppOpsManager.MODE_IGNORED || mode==AppOpsManager.MODE_ERRORED) return Grant.DENIED;
        } catch (RuntimeException | LinkageError unsupported) {
            // AOSP and some MIUI builds do not register the diagnostic name for public lookup.
        }
        return Grant.UNKNOWN;
    }
}

package local.wallpaper.liuying.twilight;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.WallpaperManager;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.ComponentName;
import android.graphics.*;
import android.graphics.drawable.*;
import android.os.Bundle;
import android.os.SystemClock;
import android.text.SpannableString;
import android.text.Spanned;
import android.text.style.ReplacementSpan;
import android.util.TypedValue;
import android.view.*;
import android.widget.*;

public final class Apply extends Activity implements TextureView.SurfaceTextureListener {
    private static final String PROJECT_URL="https://github.com/changxin-33/Firefly-Afterflare-Wallpaper";
    private static final int DIRECT=101, LIST=102, SETTINGS=103;
    private FrameLayout page, controls;
    private TextureView film;
    private ImageView still;
    private Toggle toggle;
    private boolean active, paused, failed;
    private Playback video;
    private Surface display;
    private long sent;
    private int pending;

    private int dp(float value) {
        return Math.round(value*getResources().getDisplayMetrics().density);
    }
    private FrameLayout.LayoutParams at(int width,int height,int gravity) {
        return new FrameLayout.LayoutParams(width,height,gravity);
    }
    private TextView label(CharSequence text,float size,int color) {
        TextView t=new TextView(this);
        t.setText(text); t.setTextSize(size); t.setTextColor(color);
        t.setIncludeFontPadding(false); t.setGravity(Gravity.CENTER_VERTICAL);
        return t;
    }
    // Keep the enlarged middle dot aligned to the Chinese glyphs, even on OEM fonts.
    private static final class TitleDot extends ReplacementSpan {
        private final Paint bold=new Paint();
        private final Rect bounds=new Rect();
        @Override public int getSize(Paint p,CharSequence text,int start,int end,Paint.FontMetricsInt fm) {
            return Math.round(p.getTextSize()*.84f);
        }
        @Override public void draw(Canvas canvas,CharSequence text,int start,int end,
                                   float x,int top,int baseline,int bottom,Paint p) {
            String name=text.toString();
            p.getTextBounds(name,0,start,bounds);
            float cy=baseline+bounds.exactCenterY();
            bold.set(p);
            bold.setTypeface(Typeface.create(p.getTypeface(),Typeface.BOLD));
            bold.setTextSize(p.getTextSize()*1.6f);
            bold.getTextBounds(name,start,end,bounds);
            float cx=x+getSize(p,text,start,end,null)*.5f;
            canvas.drawText(name,start,end,cx-bounds.exactCenterX(),cy-bounds.exactCenterY(),bold);
        }
    }
    private GradientDrawable fill(int a,int b,int radius) {
        GradientDrawable g=new GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT,new int[]{a,b});
        g.setCornerRadius(dp(radius));
        return g;
    }
    private TextView action(String title,int type) {
        boolean primary=type==DIRECT;
        TextView v=label(title,primary?16:13,primary?0xff111832:0xffe1e7ff);
        v.setGravity(Gravity.CENTER);
        v.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        v.setFocusable(true);
        GradientDrawable g=primary?fill(0xff99f3fb,0xffc3c5ff,28):fill(0x03ffffff,0x03ffffff,22);
        v.setBackground(new RippleDrawable(android.content.res.ColorStateList.valueOf(primary?0x45081f44:0x44ffffff),g,null));
        v.setOnClickListener(x->open(type));
        return v;
    }
    private Drawable headerBackground() {
        GradientDrawable circle=new GradientDrawable();
        circle.setShape(GradientDrawable.OVAL);
        circle.setColor(0x19e4f6ff);
        circle.setStroke(dp(.8f),0x68e4f6ff);
        return new InsetDrawable(new RippleDrawable(
                android.content.res.ColorStateList.valueOf(0x44ffffff),circle,null),dp(4));
    }
    private void openProject() {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW,android.net.Uri.parse(PROJECT_URL)));
        } catch (ActivityNotFoundException | SecurityException unavailable) {
            new AlertDialog.Builder(this).setTitle(R.string.github_unavailable)
                .setMessage(PROJECT_URL)
                .setPositiveButton(android.R.string.copy,(d,w)->{
                    ClipboardManager clipboard=getSystemService(ClipboardManager.class);
                    clipboard.setPrimaryClip(ClipData.newPlainText(getString(R.string.title),PROJECT_URL));
                })
                .setNegativeButton(android.R.string.cancel,null).show();
        }
    }
    private final class Toggle extends View {
        private final Paint ink=new Paint(Paint.ANTI_ALIAS_FLAG);
        Toggle() {
            super(Apply.this);
            setBackground(headerBackground());
            setFocusable(true);
            setOnClickListener(v->{
                if (failed) {
                    failed = paused = false;
                    video.visible(true);
                    video.restart();
                    startPreview();
                } else {
                    paused = !paused;
                    video.visible(!paused);
                }
                update();
            });
            update();
        }
        void update(){
            setContentDescription(getString(failed ? R.string.retry : paused ? R.string.resume : R.string.pause));
            invalidate();
        }
        @Override protected void onDraw(Canvas c) {
            float u=getWidth()/48f;
            c.translate(getWidth()/2f,getHeight()/2f);
            c.scale(u,u);
            ink.setColor(Color.WHITE);
            if(paused||failed){
                Path p=new Path();p.moveTo(-4,-7);p.lineTo(7,0);p.lineTo(-4,7);p.close();
                c.drawPath(p,ink);
            } else {
                c.drawRoundRect(-5,-6,-1.6f,6,1,1,ink);
                c.drawRoundRect(1.6f,-6,5,6,1,1,ink);
            }
        }
    }
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        video = new Playback(this, false, this::previewError);
        if (state != null) {
            paused = state.getBoolean("paused");
            video.restore(state.getInt("position"));
        }
        restoreFlow(state);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE |
                View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        page=new FrameLayout(this);
        page.setBackgroundColor(0xff0a0b22);
        film=new TextureView(this);
        film.setOpaque(false);
        page.addView(film,at(-1,-1,Gravity.CENTER));
        still=new ImageView(this);
        still.setScaleType(ImageView.ScaleType.CENTER_CROP);
        still.setImageResource(R.drawable.preview);
        page.addView(still,at(-1,-1,Gravity.CENTER));

        controls=new FrameLayout(this);
        page.addView(controls,at(-1,-1,Gravity.CENTER));
        controls.setOnApplyWindowInsetsListener((v,insets)->{
            // Keep the video edge-to-edge. Controls must also clear a side navigation bar.
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                Insets safe = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                v.setPadding(safe.left, safe.top, safe.right, safe.bottom);
            } else {
                int l = insets.getSystemWindowInsetLeft(), t = insets.getSystemWindowInsetTop();
                int r = insets.getSystemWindowInsetRight(), b = insets.getSystemWindowInsetBottom();
                if (android.os.Build.VERSION.SDK_INT >= 28 && insets.getDisplayCutout() != null) {
                    DisplayCutout c = insets.getDisplayCutout();
                    l = Math.max(l,c.getSafeInsetLeft()); t = Math.max(t,c.getSafeInsetTop());
                    r = Math.max(r,c.getSafeInsetRight()); b = Math.max(b,c.getSafeInsetBottom());
                }
                v.setPadding(l,t,r,b);
            }
            return insets;
        });
        LinearLayout header=new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL); header.setPadding(dp(23),dp(18),dp(18),0);
        String name=getString(R.string.title);
        SpannableString styled=new SpannableString(name);
        int dot=name.indexOf('·');
        if(dot>0) styled.setSpan(new TitleDot(),dot,dot+1,Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        TextView title=label(styled,25,Color.WHITE);
        title.setMaxLines(1);
        if (android.os.Build.VERSION.SDK_INT >= 26) title.setAutoSizeTextTypeUniformWithConfiguration(15,25,1,TypedValue.COMPLEX_UNIT_SP);
        title.setLetterSpacing(.08f);
        title.setShadowLayer(dp(6),0,dp(1),0xcc081025);
        header.addView(title,new LinearLayout.LayoutParams(0,-2,1));
        ImageButton github=new ImageButton(this);
        github.setImageResource(R.drawable.ic_github);
        github.setScaleType(ImageView.ScaleType.CENTER);
        github.setBackground(headerBackground());
        github.setContentDescription(getString(R.string.open_github));
        github.setOnClickListener(v->openProject());
        header.addView(github,new LinearLayout.LayoutParams(dp(48),dp(48)));
        toggle=new Toggle();
        header.addView(toggle,new LinearLayout.LayoutParams(dp(48),dp(48)));
        controls.addView(header,at(-1,-2,Gravity.TOP));
        addPanel();
        page.setOnClickListener(v->controls.setVisibility(controls.getVisibility()==View.VISIBLE?View.INVISIBLE:View.VISIBLE));
        film.setSurfaceTextureListener(this);
        setContentView(page);
        if (state != null && state.getBoolean("hidden")) controls.setVisibility(View.INVISIBLE);
    }
    private static final int ACCESS=104, INFO=105, CHOOSE=108;
    private TextView grantLabel, wallpaperLabel, accessButton;
    private boolean mi, visited, guiding, left, restoring;
    private SystemState stateNow;
    private final Runnable refreshLater=()->{if(active) refresh();};
    private final Runnable returned=this::afterReturn;
    private void restoreFlow(Bundle saved) {
        mi=Xiaomi.matches(this);
        if(saved!=null) {
            pending=saved.getInt("pending");
            sent=saved.getLong("sent");
            visited=saved.getBoolean("visited");
            left=saved.getBoolean("left");
            restoring=saved.getBoolean("guiding");
        }
    }
    private void saveFlow(Bundle b) {
        b.putInt("pending",pending); b.putLong("sent",sent); b.putBoolean("visited",visited);
        b.putBoolean("left",left); b.putBoolean("guiding",guiding);
    }
    private void addPanel() {
        android.content.res.Configuration config = getResources().getConfiguration();
        boolean stacked = config.screenWidthDp < 350 || config.fontScale > 1.25f;
        LinearLayout panel=new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(22),dp(34),dp(22),dp(18));
        panel.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{0x00060920,0xd0080c25,0xee070b22,0xe6080b23}));
        if(mi) {
            LinearLayout row=new LinearLayout(this);
            row.setGravity(Gravity.CENTER_VERTICAL);
            TextView service = label(getString(R.string.service),13,0xffd6ddf7);
            service.setMaxWidth(dp(105));
            row.addView(service);
            grantLabel=label("",13,Color.WHITE);
            grantLabel.setPadding(dp(10),0,dp(3),0);
            row.addView(grantLabel,new LinearLayout.LayoutParams(0,-2,1));
            accessButton=action(getString(R.string.grant),ACCESS);
            accessButton.setTextSize(12);
            accessButton.setPadding(dp(12),dp(6),dp(12),dp(6));
            accessButton.setTextColor(0xff9aedff);
            GradientDrawable g=fill(0x201eaccb,0x282b78bd,22);
            g.setStroke(dp(1),0x608ae6fd);
            accessButton.setBackground(new RippleDrawable(android.content.res.ColorStateList.valueOf(0x44ffffff),g,null));
            if (!stacked) row.addView(accessButton,new LinearLayout.LayoutParams(-2,-2));
            row.setMinimumHeight(dp(42));
            panel.addView(row);
            if (stacked) panel.addView(accessButton,new LinearLayout.LayoutParams(-1,-2));
        }
        LinearLayout row=new LinearLayout(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        TextView status = label(getString(R.string.status),13,0xffd6ddf7);
        status.setMaxWidth(dp(115));
        row.addView(status);
        wallpaperLabel=label("",13,Color.WHITE);
        wallpaperLabel.setGravity(Gravity.END|Gravity.CENTER_VERTICAL);
        wallpaperLabel.setPadding(dp(6),dp(5),0,dp(5));
        if (stacked) {
            row.setOrientation(LinearLayout.VERTICAL);
            row.setGravity(Gravity.CENTER_HORIZONTAL);
            status.setMaxWidth(Integer.MAX_VALUE);
            wallpaperLabel.setPadding(0,dp(2),0,dp(3));
            wallpaperLabel.setGravity(Gravity.CENTER);
            row.addView(wallpaperLabel,new LinearLayout.LayoutParams(-1,-2));
        } else {
            row.addView(wallpaperLabel,new LinearLayout.LayoutParams(0,-2,1));
        }
        row.setMinimumHeight(dp(32));
        panel.addView(row);
        LinearLayout.LayoutParams main=new LinearLayout.LayoutParams(-1,-2);
        main.topMargin=dp(9);
        TextView button = action(getString(R.string.apply),DIRECT);
        button.setMinHeight(dp(50));
        button.setPadding(dp(8),dp(6),dp(8),dp(6));
        panel.addView(button, main);
        ScrollView footer = new ScrollView(this);
        footer.setOverScrollMode(View.OVER_SCROLL_IF_CONTENT_SCROLLS);
        footer.addView(panel, new ScrollView.LayoutParams(-1,-2));
        FrameLayout.LayoutParams pos = at(-1,-2,Gravity.BOTTOM);
        pos.topMargin = dp(72);
        controls.addView(footer,pos);
    }
    private void refresh() {
        stateNow=new SystemState(this,mi);
        if(mi) {
            grantLabel.setText(stateNow.accessText());
            grantLabel.setTextColor(stateNow.confirmed()?0xff97f5e1:stateNow.blocked()?0xffffc29f:0xffd5d1ff);
            accessButton.setVisibility(stateNow.confirmed() || (stateNow.applied() && !stateNow.blocked())
                    ?View.GONE:View.VISIBLE);
        }
        wallpaperLabel.setText(stateNow.wallpaperText());
        wallpaperLabel.setTextColor(stateNow.applied()?0xff96f2e6:0xfff7f9ff);
    }

    private void open(int kind) {
        if (!active || pending != 0 || guiding) return;
        refresh();
        visited = false;
        if (kind == ACCESS) { guide(); return; }
        if (stateNow.unsupported || stateNow.restricted) {
            manual(stateNow.unsupported ? R.string.device_reason : R.string.policy_reason, false);
            return;
        }
        if (mi && (stateNow.blocked() || (!stateNow.confirmed() && !stateNow.applied()
                && !getPreferences(MODE_PRIVATE).getBoolean("guided", false)))) {
            guide();
            return;
        }
        go(kind);
    }

    private void guide() {
        if (!active || guiding || !mi) return;
        guiding = true;
        boolean denied = stateNow.blocked();
        String reason = getString(denied ? R.string.reason_denied : R.string.reason_unknown);
        AlertDialog.Builder dialog = new AlertDialog.Builder(this)
            .setTitle(R.string.need_access)
            .setMessage(reason + "\n\n" + getString(R.string.access_post))
            .setPositiveButton(R.string.authorize, (d,w) -> {
                visited = true;
                go(ACCESS);
            })
            .setNegativeButton(R.string.cancel, null)
            .setOnDismissListener(d -> guiding = false);
        if (!denied) dialog.setNeutralButton(R.string.already, (d,w) -> {
            visited = true;
            getPreferences(MODE_PRIVATE).edit().putBoolean("guided", true).apply();
            go(DIRECT);
        });
        dialog.show();
    }

    private void manual(int why, boolean includeSteps) {
        String message = getString(why);
        if (includeSteps) {
            if (mi && !stateNow.confirmed()) message += "\n\n" + getString(R.string.xiaomi_path);
            message += "\n\n" + getString(R.string.steps);
        }
        new AlertDialog.Builder(this).setTitle(R.string.cannot_set).setMessage(message)
            .setPositiveButton(R.string.back, null).show();
    }

    private Intent request(int kind) {
        switch (kind) {
            case ACCESS: return Xiaomi.editor(this);
            case INFO:
                return new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        android.net.Uri.fromParts("package",getPackageName(),null));
            case DIRECT:
                return new Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER)
                        .putExtra(WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT,new ComponentName(this,Twilight.class));
            case LIST: return new Intent(WallpaperManager.ACTION_LIVE_WALLPAPER_CHOOSER);
            case CHOOSE: return new Intent(Intent.ACTION_SET_WALLPAPER);
            default: return new Intent("android.settings.WALLPAPER_SETTINGS");
        }
    }

    // Try the public actions first. Some ROMs also expose a settings-only action.
    private void go(int kind) {
        if (!active || pending != 0 || isFinishing() || isDestroyed()) return;
        if (!mi && (kind == ACCESS || kind == INFO)) return;
        page.removeCallbacks(returned);
        sent = SystemClock.elapsedRealtime();
        pending = kind;
        left = false;
        try {
            startActivityForResult(request(kind),kind);
        } catch (RuntimeException problem) {
            pending = 0;
            if (kind == ACCESS) { go(INFO); return; }
            if (kind == INFO) { manual(R.string.no_access_ui, true); return; }
            if (kind == DIRECT && mi && !visited && problem instanceof SecurityException && !stateNow.confirmed()) {
                guide(); return;
            }
            if (kind == DIRECT) go(LIST);
            else if (kind == LIST) go(CHOOSE);
            else if (kind == CHOOSE) go(SETTINGS);
            else manual(R.string.no_picker, true);
        }
    }

    private void resumeFlow() {
        refresh();
        if(restoring && pending==0){
            restoring=false;
            if(mi && !stateNow.confirmed())guide();
        }
        if(pending!=0 && left) scheduleReturn();
        page.removeCallbacks(refreshLater);
        page.postDelayed(refreshLater,1150);
    }
    private void scheduleReturn() {
        page.removeCallbacks(returned);
        page.postDelayed(returned,270);
    }
    @Override protected void onActivityResult(int code,int result,Intent data) {
        super.onActivityResult(code,result,data);
        if(code!=pending || pending==0)return;
        left=true;
        if(active)scheduleReturn();
    }
    private void afterReturn() {
        if(!active || !left || pending==0 || isFinishing() || isDestroyed())return;
        int kind=pending;
        pending=0; left=false;
        boolean quick=SystemClock.elapsedRealtime()-sent<1650;
        refresh();
        if(kind==ACCESS || kind==INFO) {
            if(stateNow.confirmed()) {go(DIRECT);return;}
            if(quick && kind==ACCESS) {go(INFO);return;}
            if(stateNow.blocked()){
                Toast.makeText(this, R.string.still_off, Toast.LENGTH_LONG).show();
                return;
            }
            if (quick) { manual(R.string.permission_closed, true); return; }
            getPreferences(MODE_PRIVATE).edit().putBoolean("guided",true).apply();
            go(DIRECT);
            return;
        }
        if (stateNow.applied() || !quick) return;
        if (kind == DIRECT && mi && !visited && !stateNow.confirmed()) { guide(); return; }
        // A picker that closes immediately did not necessarily apply anything.
        // Let the user opt in to the next entry point. Never reopen a cancelled picker.
        if (kind == DIRECT || kind == LIST) {
            boolean first = kind == DIRECT;
            String reason = getString(first ? R.string.preview_return : R.string.list_return);
            if (mi && !stateNow.confirmed()) reason += "\n" + getString(R.string.check_permission);
            new AlertDialog.Builder(this).setTitle(R.string.unverified)
                .setMessage(reason + "\n\n" + getString(first ? R.string.pick_list : R.string.pick_settings))
                .setPositiveButton(first ? R.string.open_list : R.string.open_settings,(d,w) -> go(first ? LIST : CHOOSE))
                .setNegativeButton(R.string.back,null).show();
        } else if (kind == CHOOSE) {
            new AlertDialog.Builder(this).setTitle(R.string.unverified)
                .setMessage(getString(R.string.settings_return) + "\n\n" + getString(R.string.steps))
                .setPositiveButton(R.string.open_settings, (d,w) -> go(SETTINGS))
                .setNegativeButton(R.string.back,null).show();
        } else manual(R.string.settings_return, true);
    }

    private void resize(int w, int h) {
        if (w <= 0 || h <= 0) return;
        float ratio = Playback.ASPECT * h / w;
        Matrix transform = new Matrix();
        transform.setScale(Math.max(1f,ratio), Math.max(1f,1f/ratio), w*.5f, h*.5f);
        film.setTransform(transform);
    }

    private void startPreview() {
        if (!active || failed || !film.isAvailable()) return;
        SurfaceTexture texture = film.getSurfaceTexture();
        if (texture == null) return;
        if (display == null) display = new Surface(texture);
        int w = film.getWidth(), h = film.getHeight();
        resize(w,h);
        video.attach(display,w,h);
        // When restoring a paused preview, draw one decoded frame before pausing.
        video.visible(!paused || still.getVisibility() == View.VISIBLE);
    }

    private void previewError() {
        failed = true;
        still.setVisibility(View.VISIBLE);
        toggle.update();
        controls.setVisibility(View.VISIBLE);
        Toast.makeText(this,R.string.preview_error,Toast.LENGTH_LONG).show();
    }

    private void stopPreview() {
        video.visible(false);
        video.detach();
        still.setVisibility(View.VISIBLE);
        if (display != null) {
            display.release();
            display = null;
        }
    }

    @Override protected void onResume() {
        super.onResume();
        active = true;
        resumeFlow();
        startPreview();
    }
    @Override protected void onPause() {
        active = false;
        if (pending != 0) left = true;
        page.removeCallbacks(returned);
        page.removeCallbacks(refreshLater);
        stopPreview();
        super.onPause();
    }
    @Override protected void onSaveInstanceState(Bundle state) {
        state.putBoolean("paused",paused);
        state.putInt("position",video.position());
        state.putBoolean("hidden",controls.getVisibility() != View.VISIBLE);
        saveFlow(state);
        super.onSaveInstanceState(state);
    }
    @Override public void onSurfaceTextureAvailable(SurfaceTexture s,int w,int h) {
        resize(w,h);
        startPreview();
    }
    @Override public void onSurfaceTextureSizeChanged(SurfaceTexture s,int w,int h) {
        resize(w,h);
        if (active && !failed && display != null) {
            video.attach(display,w,h);
            if (still.getVisibility() == View.VISIBLE) video.visible(true);
        }
    }
    @Override public boolean onSurfaceTextureDestroyed(SurfaceTexture s) {
        stopPreview();
        return true;
    }
    @Override public void onSurfaceTextureUpdated(SurfaceTexture s) {
        if (active && !failed && display != null) {
            video.frame();
            still.setVisibility(View.INVISIBLE);
            if (paused) video.visible(false);
        }
    }
}

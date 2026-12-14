package guide.assistive.lab;

import android.accessibilityservice.AccessibilityService;
import android.graphics.*;
import android.hardware.HardwareBuffer;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.*;
import android.view.accessibility.*;
import java.util.ArrayList;
import java.util.List;

/** Isolated API34 fixture test. No AI, network, automatic taps or gestures. */
public final class LabService extends AccessibilityService {
    private final Handler main = new Handler(Looper.getMainLooper());
    private final Runnable inspect = this::inspectWindow;
    private WindowManager manager;
    private View ring;
    private Rect shown;
    private int shownWindow = -1;
    private long generation;
    @Override protected void onServiceConnected() {
        manager = getSystemService(WindowManager.class);
        Log.i("PhoneGuideLab", "service_connected");
        main.post(inspect);
    }
    @Override public void onAccessibilityEvent(AccessibilityEvent event) {
        main.removeCallbacks(inspect); main.postDelayed(inspect, 150);
    }
    private void inspectWindow() {
        if (manager == null) return;
        AccessibilityWindowInfo target = null;
        for (AccessibilityWindowInfo window : getWindows()) {
            if (window.getType() != AccessibilityWindowInfo.TYPE_APPLICATION ||
                !(window.isActive() || window.isFocused())) continue;
            AccessibilityNodeInfo root = window.getRoot();
            if (root != null && "com.kakao.talk".equals(String.valueOf(root.getPackageName()))) target = window;
        }
        if (target == null) { hide("not_fixture"); return; }
        AccessibilityNodeInfo root = target.getRoot();
        List<Rect> matches = new ArrayList<>(); collect(root, matches);
        if (matches.size() != 1) { hide("target_not_unique"); return; }
        Rect box = matches.get(0);
        if (box.isEmpty()) { hide("empty_target"); return; }
        int windowId = target.getId();
        if (box.equals(shown) && shownWindow == windowId && ring != null) return;
        hide("target_changed");
        shown = new Rect(box); shownWindow = windowId;
        final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        paint.setColor(Color.RED); paint.setStyle(Paint.Style.STROKE); paint.setStrokeWidth(12);
        ring = new View(this) {
            @Override protected void onDraw(Canvas canvas) {
                canvas.drawOval(new RectF(7, 7, getWidth()-7, getHeight()-7), paint);
            }
        };
        WindowManager.LayoutParams params = new WindowManager.LayoutParams(box.width(), box.height(),
            WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE | WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE |
            WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN, PixelFormat.TRANSLUCENT);
        params.gravity = Gravity.TOP | Gravity.LEFT; params.x = box.left; params.y = box.top;
        params.setTitle("PhoneGuideLabRing");
        manager.addView(ring, params);
        long epoch = ++generation;
        Log.i("PhoneGuideLab", "ring_added box=" + box.toShortString());
        main.postDelayed(() -> capture(windowId, epoch), 400);
    }
    private void collect(AccessibilityNodeInfo node, List<Rect> matches) {
        if (node == null) return;
        CharSequence value = node.getText();
        if (node.isVisibleToUser() && value != null &&
            "프로필편집".equals(value.toString().replaceAll("\\s+", ""))) {
            Rect box = new Rect(); node.getBoundsInScreen(box); matches.add(box);
        }
        for (int i=0;i<node.getChildCount();i++) collect(node.getChild(i), matches);
    }
    private void capture(int windowId, long epoch) {
        if (epoch != generation || ring == null) return;
        takeScreenshotOfWindow(windowId, getMainExecutor(), new TakeScreenshotCallback() {
            @Override public void onSuccess(ScreenshotResult result) {
                HardwareBuffer buffer = result.getHardwareBuffer();
                Bitmap hardware = Bitmap.wrapHardwareBuffer(buffer, result.getColorSpace());
                try {
                    if (hardware == null || epoch != generation) return;
                    Bitmap cpu = hardware.copy(Bitmap.Config.ARGB_8888, false);
                    int[] row = new int[cpu.getWidth()]; long red = 0;
                    for (int y=0;y<cpu.getHeight();y++) {
                        cpu.getPixels(row,0,row.length,0,y,row.length,1);
                        for (int color : row) if (Color.red(color)>200 && Color.green(color)<90 && Color.blue(color)<90) red++;
                    }
                    Log.i("PhoneGuideLab", "window_capture size="+cpu.getWidth()+"x"+cpu.getHeight()+" red_pixels="+red);
                    cpu.recycle();
                } finally { if (hardware != null) hardware.recycle(); buffer.close(); }
            }
            @Override public void onFailure(int code) { Log.w("PhoneGuideLab", "window_capture_error="+code); }
        });
    }
    private void hide(String reason) {
        generation++;
        if (ring != null && manager != null) { manager.removeView(ring); ring = null; Log.i("PhoneGuideLab", "ring_removed reason="+reason); }
        shown = null; shownWindow = -1;
    }
    @Override public void onInterrupt() { hide("interrupted"); }
    @Override public void onDestroy() { main.removeCallbacksAndMessages(null); hide("destroyed"); super.onDestroy(); }
}

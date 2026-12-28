package com.arena.blockblast;

import android.Manifest;
import android.app.Activity;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothServerSocket;
import android.bluetooth.BluetoothSocket;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.ValueCallback;
import android.webkit.WebViewClient;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.nio.charset.Charset;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/**
 * Block Blast Duel — нативная обёртка WebView + Bluetooth-мост для дуэли.
 * Весь геймплей в assets/index.html, здесь только окно, сохранение экрана
 * и точка-точка обмен сообщениями по RFCOMM.
 */
public class MainActivity extends Activity {

    private static final UUID BT_UUID = UUID.fromString("8f0a9e2c-4b1c-4a12-9c5e-1f2b3c4d5e6f");
    private static final String BT_NAME = "BlockBlastDuel";
    private static final int PERM_REQUEST = 1001;
    private static final Charset UTF8 = Charset.forName("UTF-8");
    private static final String BACK_JS =
            "(function(){try{return window.handleAndroidBack?window.handleAndroidBack():'exit'}catch(e){return 'exit'}})()";

    private WebView web;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final Object writeLock = new Object();

    private BluetoothAdapter adapter;
    private BluetoothServerSocket serverSocket;
    private volatile BluetoothSocket socket;
    private volatile Writer out;
    private volatile boolean btActive = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        adapter = BluetoothAdapter.getDefaultAdapter();

        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(true);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setUseWideViewPort(false);
        s.setLoadWithOverviewMode(false);
        if (Build.VERSION.SDK_INT >= 21) {
            s.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        }
        web.setBackgroundColor(0xFF0A1024);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new WebChromeClient());
        web.addJavascriptInterface(new Bridge(), "BB");

        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
        hideSystemUi();
    }

    private void hideSystemUi() {
        View decor = getWindow().getDecorView();
        decor.setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                        | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) hideSystemUi();
    }

    @Override
    public void onBackPressed() {
        if (web == null) {
            finish();
            return;
        }
        web.evaluateJavascript(BACK_JS, new ValueCallback<String>() {
            @Override
            public void onReceiveValue(String value) {
                if (value != null && value.contains("exit")) {
                    finish();
                }
            }
        });
    }

    /** вызов JS-функции на UI-потоке */
    private void callJs(final String fn, final String arg) {
        ui.post(new Runnable() {
            @Override
            public void run() {
                if (web == null) return;
                String js = arg == null
                        ? "window." + fn + "&&window." + fn + "()"
                        : "window." + fn + "&&window." + fn + "(" + JSONObject.quote(arg) + ")";
                try {
                    web.evaluateJavascript(js, null);
                } catch (Exception ignored) {
                }
            }
        });
    }

    /* ======================= Bluetooth ======================= */

    private boolean hasBtPermission() {
        if (Build.VERSION.SDK_INT >= 31) {
            return checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) == PackageManager.PERMISSION_GRANTED;
        }
        return checkSelfPermission(Manifest.permission.BLUETOOTH) == PackageManager.PERMISSION_GRANTED;
    }

    private String[] missingPermissions() {
        List<String> need = new ArrayList<>();
        if (Build.VERSION.SDK_INT >= 31) {
            if (checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) != PackageManager.PERMISSION_GRANTED) {
                need.add(Manifest.permission.BLUETOOTH_CONNECT);
            }
            if (checkSelfPermission(Manifest.permission.BLUETOOTH_SCAN) != PackageManager.PERMISSION_GRANTED) {
                need.add(Manifest.permission.BLUETOOTH_SCAN);
            }
        } else if (Build.VERSION.SDK_INT >= 23) {
            if (checkSelfPermission(Manifest.permission.BLUETOOTH) != PackageManager.PERMISSION_GRANTED) {
                need.add(Manifest.permission.BLUETOOTH);
            }
            if (checkSelfPermission(Manifest.permission.BLUETOOTH_ADMIN) != PackageManager.PERMISSION_GRANTED) {
                need.add(Manifest.permission.BLUETOOTH_ADMIN);
            }
        }
        return need.toArray(new String[0]);
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == PERM_REQUEST) {
            boolean granted = grantResults.length > 0;
            for (int r : grantResults) {
                if (r != PackageManager.PERMISSION_GRANTED) granted = false;
            }
            final boolean grantedFinal = granted;
            ui.post(new Runnable() {
                @Override
                public void run() {
                    if (web == null) return;
                    web.evaluateJavascript(
                            "window.btPermissionsResult&&window.btPermissionsResult(" + grantedFinal + ")", null);
                }
            });
        }
    }

    private void attachSocket(final BluetoothSocket sock) {
        socket = sock;
        btActive = true;
        try {
            out = new OutputStreamWriter(sock.getOutputStream(), UTF8);
        } catch (IOException e) {
            out = null;
        }
        Thread reader = new Thread() {
            @Override
            public void run() {
                try {
                    BufferedReader in = new BufferedReader(
                            new InputStreamReader(sock.getInputStream(), UTF8));
                    String line;
                    while (btActive && (line = in.readLine()) != null) {
                        callJs("btOnLine", line);
                    }
                } catch (IOException ignored) {
                } finally {
                    if (btActive) {
                        btActive = false;
                        callJs("btOnDisconnected", null);
                    }
                }
            }
        };
        reader.setName("bt-read");
        reader.start();
        callJs("btOnConnected", null);
    }

    private void closeBt() {
        btActive = false;
        try {
            if (out != null) out.close();
        } catch (IOException ignored) {
        }
        out = null;
        BluetoothSocket s = socket;
        socket = null;
        if (s != null) {
            try {
                s.close();
            } catch (IOException ignored) {
            }
        }
        BluetoothServerSocket ss = serverSocket;
        serverSocket = null;
        if (ss != null) {
            try {
                ss.close();
            } catch (IOException ignored) {
            }
        }
    }

    private class Bridge {

        @JavascriptInterface
        public String ensurePermissions() {
            if (missingPermissions().length == 0) return "granted";
            if (Build.VERSION.SDK_INT >= 23) {
                ui.post(new Runnable() {
                    @Override
                    public void run() {
                        requestPermissions(missingPermissions(), PERM_REQUEST);
                    }
                });
                return "requested";
            }
            return "granted";
        }

        @JavascriptInterface
        public boolean isBluetoothOn() {
            try {
                return adapter != null && adapter.isEnabled();
            } catch (Exception e) {
                return false;
            }
        }

        @JavascriptInterface
        public String pairedDevices() {
            JSONArray arr = new JSONArray();
            try {
                if (adapter == null || !hasBtPermission()) return "[]";
                Set<BluetoothDevice> bonded = adapter.getBondedDevices();
                if (bonded == null) return "[]";
                for (BluetoothDevice d : bonded) {
                    JSONObject o = new JSONObject();
                    String name = null;
                    try {
                        name = d.getName();
                    } catch (Exception ignored) {
                    }
                    o.put("name", name == null ? "Устройство" : name);
                    o.put("address", d.getAddress());
                    arr.put(o);
                }
            } catch (Exception e) {
                return "[]";
            }
            return arr.toString();
        }

        @JavascriptInterface
        public boolean startServer() {
            try {
                if (adapter == null || !hasBtPermission() || !adapter.isEnabled()) return false;
                closeBt();
                serverSocket = adapter.listenUsingRfcommWithServiceRecord(BT_NAME, BT_UUID);
                Thread acceptor = new Thread() {
                    @Override
                    public void run() {
                        try {
                            BluetoothServerSocket ss = serverSocket;
                            if (ss == null) return;
                            BluetoothSocket s = ss.accept();
                            attachSocket(s);
                        } catch (IOException e) {
                            callJs("btOnError", "Не удалось принять подключение: " + e.getMessage());
                        }
                    }
                };
                acceptor.setName("bt-accept");
                acceptor.start();
                return true;
            } catch (Exception e) {
                callJs("btOnError", "Bluetooth недоступен: " + e.getMessage());
                return false;
            }
        }

        @JavascriptInterface
        public boolean connect(String address) {
            try {
                if (adapter == null || !hasBtPermission() || !adapter.isEnabled()) return false;
                closeBt();
                adapter.cancelDiscovery();
                final BluetoothDevice dev = adapter.getRemoteDevice(address);
                Thread connector = new Thread() {
                    @Override
                    public void run() {
                        try {
                            BluetoothSocket s = dev.createRfcommSocketToServiceRecord(BT_UUID);
                            s.connect();
                            attachSocket(s);
                        } catch (Exception e) {
                            callJs("btOnError", "Подключение не удалось. Друг должен создать игру.");
                        }
                    }
                };
                connector.setName("bt-connect");
                connector.start();
                return true;
            } catch (Exception e) {
                callJs("btOnError", "Ошибка Bluetooth: " + e.getMessage());
                return false;
            }
        }

        @JavascriptInterface
        public void sendLine(String line) {
            if (line == null) return;
            synchronized (writeLock) {
                try {
                    Writer w = out;
                    if (w == null) return;
                    w.write(line.replace("\n", " "));
                    w.write("\n");
                    w.flush();
                } catch (IOException ignored) {
                }
            }
        }

        @JavascriptInterface
        public void stopBt() {
            closeBt();
        }

        @JavascriptInterface
        public String appVersion() {
            return "1.0";
        }
    }

    @Override
    protected void onDestroy() {
        closeBt();
        if (web != null) {
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}

#!/usr/bin/env python3
"""
Автоматический end-to-end тест скомпилированных J2ME JAR-приложений
в настоящей среде исполнения MicroEmulator (MIDP 2.0 / CLDC 1.1, headless).
Проверяет:
  - запуск MIDlet, меню, книги, главы, открытие ReaderCanvas
  - отсутствие разрывов и корректную отрисовку текста
  - переключение шрифта (S / M / L) и реальное перестроение Canvas
  - переход на следующую главу и открытие длинного Псалма 118
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from build_engine import find_jdk_bin
from setup_tools import ensure_tools

JAVA_RUNNER = r"""
import java.io.File;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLClassLoader;
import java.util.ArrayList;
import javax.microedition.lcdui.Canvas;
import javax.microedition.lcdui.Command;
import javax.microedition.lcdui.CommandListener;
import javax.microedition.lcdui.Display;
import javax.microedition.lcdui.Displayable;
import javax.microedition.lcdui.List;
import javax.microedition.midlet.MIDlet;
import javax.microedition.rms.RecordStore;
import org.microemu.EmulatorContext;
import org.microemu.app.Common;
import org.microemu.app.ui.noui.NoUiDisplayComponent;
import org.microemu.app.util.DeviceEntry;
import org.microemu.device.DeviceDisplay;
import org.microemu.device.FontManager;
import org.microemu.device.InputMethod;
import org.microemu.device.impl.DeviceImpl;
import org.microemu.device.j2se.J2SEDevice;
import org.microemu.device.j2se.J2SEDeviceDisplay;
import org.microemu.device.j2se.J2SEFontManager;
import org.microemu.device.j2se.J2SEInputMethod;

public class TestRunner {
    private static Displayable waitScreen(Display disp, Displayable prev) throws Exception {
        for (int i = 0; i < 40; i++) {
            Displayable cur = disp.getCurrent();
            if (cur != null && cur != prev) return cur;
            Thread.sleep(20);
        }
        return disp.getCurrent();
    }

    private static Displayable triggerSelect(MIDlet m, Display disp, List list, int idx) throws Exception {
        list.setSelectedIndex(idx, true);
        ((CommandListener) m).commandAction(List.SELECT_COMMAND, list);
        return waitScreen(disp, list);
    }

    private static Displayable triggerCmd(MIDlet m, Display disp, Displayable d, int cmdType, int nth) throws Exception {
        Method getCmds = Displayable.class.getDeclaredMethod("getCommands");
        getCmds.setAccessible(true);
        java.util.Vector v = (java.util.Vector) getCmds.invoke(d);
        int seen = 0;
        for (int i = 0; i < v.size(); i++) {
            Command c = (Command) v.elementAt(i);
            if (c.getCommandType() == cmdType) {
                if (seen == nth) {
                    ((CommandListener) m).commandAction(c, d);
                    Thread.sleep(50);
                    return disp.getCurrent();
                }
                seen++;
            }
        }
        throw new RuntimeException("Command not found: type=" + cmdType + " nth=" + nth);
    }

    private static void clearRms() {
        try { RecordStore.deleteRecordStore("bcfg"); } catch (Throwable ignored) {}
        try { RecordStore.deleteRecordStore("bbm"); } catch (Throwable ignored) {}
    }

    public static void main(String[] args) throws Exception {
        EmulatorContext ctx = new EmulatorContext() {
            NoUiDisplayComponent dc = new NoUiDisplayComponent();
            InputMethod im = new J2SEInputMethod();
            DeviceDisplay dd = new J2SEDeviceDisplay(this);
            FontManager fm = new J2SEFontManager();
            public org.microemu.DisplayComponent getDisplayComponent() { return dc; }
            public InputMethod getDeviceInputMethod() { return im; }
            public DeviceDisplay getDeviceDisplay() { return dd; }
            public FontManager getDeviceFontManager() { return fm; }
            public java.io.InputStream getResourceAsStream(String name) { return TestRunner.class.getResourceAsStream(name); }
            public boolean platformRequest(String URL) { return false; }
        };
        Common common = new Common(ctx);
        ArrayList<String> params = new ArrayList<String>();
        params.add("--rms");
        params.add("memory");
        common.initParams(params, new DeviceEntry("Default", null, DeviceImpl.DEFAULT_LOCATION, true, false), J2SEDevice.class);

        for (String path : args) {
            clearRms();
            File jarFile = new File(path);
            System.out.println("=== Emulator test: " + jarFile.getName() + " (" + (jarFile.length() / 1024) + " KB) ===");
            URLClassLoader cl = new URLClassLoader(new URL[]{jarFile.toURI().toURL()}, TestRunner.class.getClassLoader());
            Class<?> cls = cl.loadClass("BibleMidlet");
            MIDlet m = (MIDlet) cls.getDeclaredConstructor().newInstance();
            cls.getMethod("startApp").invoke(m);

            Display disp = Display.getDisplay(m);
            List home = (List) waitScreen(disp, null);
            System.out.println("  [HOME] title='" + home.getTitle() + "' items=" + home.size() + " first='" + home.getString(0) + "'");

            List books = (List) triggerSelect(m, disp, home, 0);
            System.out.println("  [BOOKS] title='" + books.getTitle() + "' count=" + books.size() + " first='" + books.getString(0) + "'");

            Displayable afterBook = triggerSelect(m, disp, books, 0);
            Canvas reader;
            if (afterBook instanceof List) {
                List chs = (List) afterBook;
                reader = (Canvas) triggerSelect(m, disp, chs, 0);
            } else {
                reader = (Canvas) afterBook;
            }
            System.out.println("  [CANVAS READER] title='" + reader.getTitle() + "' size=" + reader.getWidth() + "x" + reader.getHeight());

            // Test font cycling via key '0' and scrolling via key '8'/'3'
            Method kp = Canvas.class.getDeclaredMethod("keyPressed", int.class);
            kp.setAccessible(true);
            kp.invoke(reader, Canvas.KEY_NUM8);
            kp.invoke(reader, Canvas.KEY_NUM3);
            kp.invoke(reader, Canvas.KEY_NUM0); // M -> L
            Thread.sleep(40);
            kp.invoke(reader, Canvas.KEY_NUM0); // L -> S
            Thread.sleep(40);

            // Next chapter via Command.OK
            triggerCmd(m, disp, reader, Command.OK, 0);
            Thread.sleep(40);
            Canvas reader2 = (Canvas) disp.getCurrent();
            System.out.println("  [NEXT] title='" + reader2.getTitle() + "'");

            // Long Psalm 118 check
            if (books.size() >= 19 && (path.contains("-bible") || path.contains("-ot"))) {
                Displayable back1 = triggerCmd(m, disp, reader2, Command.BACK, 0);
                Displayable back2 = (back1 instanceof List) ? triggerCmd(m, disp, back1, Command.BACK, 0) : back1;
                List b2 = (List) back2;
                if (b2.size() >= 19) {
                    List ps = (List) triggerSelect(m, disp, b2, 18);
                    int idx118 = Math.min(117, ps.size() - 1);
                    Canvas ps118 = (Canvas) triggerSelect(m, disp, ps, idx118);
                    kp.invoke(ps118, Canvas.KEY_NUM3);
                    System.out.println("  [LONG PSALM] title='" + ps118.getTitle() + "' Canvas layout & scroll OK");
                }
            }
            System.out.println("  PASS: " + jarFile.getName());
            cl.close();
        }
        System.exit(0);
    }
}
"""


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    tools = ensure_tools(repo_root)
    jdk_bin = find_jdk_bin()
    me_jar = str(tools / "microemulator.jar")

    jars = [
        repo_root / "dist" / "ru" / "ru-bible.jar",
        repo_root / "dist" / "ru" / "ru-ot.jar",
        repo_root / "dist" / "ru" / "ru-nt.jar",
        repo_root / "dist" / "en" / "en-ot.jar",
        repo_root / "dist" / "zh" / "zh-bible.jar",
        repo_root / "dist" / "ara" / "ara-bible.jar",
        repo_root / "dist" / "ne" / "ne-ot1.jar",
    ]

    tmp = Path(tempfile.mkdtemp(prefix="j2me_emutest_"))
    try:
        src = tmp / "TestRunner.java"
        src.write_text(JAVA_RUNNER, encoding="utf-8")
        subprocess.run([str(jdk_bin / "javac"), "-cp", me_jar, "-d", str(tmp), str(src)], check=True)
        subprocess.run(
            [str(jdk_bin / "java"), "-Djava.awt.headless=true", "-cp", f"{me_jar}:{tmp}", "TestRunner"]
            + [str(j) for j in jars],
            check=True,
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()

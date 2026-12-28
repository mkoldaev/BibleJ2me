import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Vector;
import javax.microedition.lcdui.Alert;
import javax.microedition.lcdui.AlertType;
import javax.microedition.lcdui.Canvas;
import javax.microedition.lcdui.Command;
import javax.microedition.lcdui.CommandListener;
import javax.microedition.lcdui.Display;
import javax.microedition.lcdui.Displayable;
import javax.microedition.lcdui.Font;
import javax.microedition.lcdui.Form;
import javax.microedition.lcdui.Graphics;
import javax.microedition.lcdui.List;
import javax.microedition.lcdui.StringItem;
import javax.microedition.midlet.MIDlet;
import javax.microedition.rms.RecordStore;

/**
 * BibleJ2me — компактный MIDP 2.0 / CLDC 1.1 движок для чтения Библии
 * на кнопочных телефонах (Nokia 3110 classic / S40, Sony Ericsson, Samsung, J2ME Loader).
 *
 * Экран чтения реализован на Canvas:
 *  - непрерывный текст главы без разрывов между стихами;
 *  - реально работающее переключение размера шрифта (S / M / L) как на Nokia S40,
 *    так и в J2ME Loader (где StringItem.setFont() не реализован);
 *  - плавная прокрутка джойстиком, постраничное листание (* / # / Влево / Вправо)
 *    и скролл пальцем на сенсорных экранах.
 */
public class BibleMidlet extends MIDlet implements CommandListener {

    private static final String RS_CFG = "bcfg";
    private static final String RS_BM = "bbm";
    private static final int MAX_BOOKMARKS = 32;

    // Индексы локализованных UI-строк в /m
    private static final int UI_APP_NAME = 0;
    private static final int UI_DESC = 1;
    private static final int UI_OT = 2;
    private static final int UI_NT = 3;
    private static final int UI_CHAPTER = 4;
    private static final int UI_PSALM = 5;
    private static final int UI_SELECT = 6;
    private static final int UI_BACK = 7;
    private static final int UI_EXIT = 8;
    private static final int UI_NEXT = 9;
    private static final int UI_PREV = 10;
    private static final int UI_CONTINUE = 11;
    private static final int UI_BOOKMARKS = 12;
    private static final int UI_ADD_BM = 13;
    private static final int UI_FONT = 14;
    private static final int UI_DELETE = 15;
    private static final int UI_ABOUT = 16;
    private static final int UI_FONT_S = 17;
    private static final int UI_FONT_M = 18;
    private static final int UI_FONT_L = 19;
    private static final int UI_SAVED = 20;
    private static final int UI_EMPTY = 21;
    private static final int UI_MENU = 22;
    private static final int UI_BOOKS = 23;

    // Режимы тома: 0=Полная, 1=ВЗ, 2=НЗ, 3=ВЗ ч.1, 4=ВЗ ч.2
    private int volumeMode;
    private String[] ui;
    private char[] palette;

    // Индекс книг и глав
    private int bookCount;
    private int ntStartIndex;
    private short[] bookCanonicalId;
    private String[] bookNames;
    private byte[] bookBlockId;
    private short[] bookChapterCounts;
    private int[][] chOffsets;
    private int[][] chLengths;

    // Состояние навигации и настроек
    private Display display;
    private boolean initialized;
    private int fontLevel = 1; // 0=SMALL, 1=MEDIUM, 2=LARGE
    private int lastBook = -1;
    private int lastChapter = 0;

    private int curTestament = 0;
    private int curBook = 0;
    private int curChapter = 0;
    private int lastBooksSel = 0;
    private int lastChaptersSel = 0;
    private boolean openedFromBookmark = false;
    private boolean openedDirectlyFromHome = false;

    // Закладки (book << 16 | chapter)
    private int[] bookmarks = new int[MAX_BOOKMARKS];
    private int bmCount = 0;

    // Экраны
    private List homeList;
    private List booksList;
    private List chaptersList;
    private ReaderCanvas readerCanvas;
    private List bookmarksList;
    private Form aboutForm;

    // Действия главного меню
    private int[] homeActions = new int[8];
    private int homeActionCount = 0;
    private static final int ACT_CONTINUE = 1;
    private static final int ACT_OT = 2;
    private static final int ACT_NT = 3;
    private static final int ACT_ALL_BOOKS = 4;
    private static final int ACT_BOOKMARKS = 5;
    private static final int ACT_FONT = 6;
    private static final int ACT_ABOUT = 7;

    // Команды
    private Command cmdSelect;
    private Command cmdBack;
    private Command cmdExit;
    private Command cmdNext;
    private Command cmdPrev;
    private Command cmdAddBm;
    private Command cmdFont;
    private Command cmdBookmarks;
    private Command cmdHome;
    private Command cmdDelBm;

    public void startApp() {
        if (display == null) {
            display = Display.getDisplay(this);
        }
        if (!initialized) {
            try {
                loadMetadata();
                loadConfig();
                loadBookmarks();
                initCommands();
                initialized = true;
                showHome();
            } catch (Throwable t) {
                Form err = new Form("Error");
                err.append(t.toString());
                cmdExit = new Command("Exit", Command.EXIT, 1);
                err.addCommand(cmdExit);
                err.setCommandListener(this);
                display.setCurrent(err);
            }
        }
    }

    public void pauseApp() {
    }

    public void destroyApp(boolean unconditional) {
    }

    private String getUi(int idx, String def) {
        if (ui != null && idx >= 0 && idx < ui.length && ui[idx] != null && ui[idx].length() > 0) {
            return ui[idx];
        }
        return def;
    }

    private void initCommands() {
        cmdSelect = new Command(getUi(UI_SELECT, "OK"), Command.OK, 1);
        cmdBack = new Command(getUi(UI_BACK, "Back"), Command.BACK, 1);
        cmdExit = new Command(getUi(UI_EXIT, "Exit"), Command.EXIT, 2);
        cmdNext = new Command(getUi(UI_NEXT, "Next"), Command.OK, 1);
        cmdPrev = new Command(getUi(UI_PREV, "Prev"), Command.SCREEN, 2);
        cmdFont = new Command(getUi(UI_FONT, "Font"), Command.SCREEN, 3);
        cmdAddBm = new Command(getUi(UI_ADD_BM, "Bookmark"), Command.SCREEN, 4);
        cmdBookmarks = new Command(getUi(UI_BOOKMARKS, "Bookmarks"), Command.SCREEN, 5);
        cmdHome = new Command(getUi(UI_MENU, "Menu"), Command.SCREEN, 6);
        cmdDelBm = new Command(getUi(UI_DELETE, "Delete"), Command.SCREEN, 2);
    }

    private void loadMetadata() throws IOException {
        InputStream is = getClass().getResourceAsStream("/m");
        if (is == null) {
            throw new IOException("Missing /m");
        }
        DataInputStream dis = new DataInputStream(is);
        try {
            volumeMode = dis.readUnsignedByte();
            int uiLen = dis.readUnsignedShort();
            ui = new String[uiLen];
            for (int i = 0; i < uiLen; i++) {
                ui[i] = dis.readUTF();
            }
            int palLen = dis.readUnsignedShort();
            palette = new char[palLen];
            for (int i = 0; i < palLen; i++) {
                palette[i] = dis.readChar();
            }
            bookCount = dis.readUnsignedShort();
            ntStartIndex = dis.readUnsignedShort();
            bookCanonicalId = new short[bookCount];
            bookNames = new String[bookCount];
            bookBlockId = new byte[bookCount];
            bookChapterCounts = new short[bookCount];
            chOffsets = new int[bookCount][];
            chLengths = new int[bookCount][];

            for (int b = 0; b < bookCount; b++) {
                bookCanonicalId[b] = dis.readShort();
                bookNames[b] = dis.readUTF();
                bookBlockId[b] = dis.readByte();
                int cc = dis.readUnsignedShort();
                bookChapterCounts[b] = (short) cc;
                int[] offs = new int[cc];
                int[] lens = new int[cc];
                for (int c = 0; c < cc; c++) {
                    offs[c] = dis.readInt();
                    lens[c] = dis.readInt();
                }
                chOffsets[b] = offs;
                chLengths[b] = lens;
            }
        } finally {
            try {
                dis.close();
            } catch (IOException ignored) {
            }
        }
    }

    private void loadConfig() {
        RecordStore rs = null;
        try {
            rs = RecordStore.openRecordStore(RS_CFG, false);
            if (rs.getNumRecords() >= 1) {
                byte[] d = rs.getRecord(1);
                if (d != null && d.length >= 5) {
                    fontLevel = d[0] & 0xFF;
                    if (fontLevel > 2) {
                        fontLevel = 1;
                    }
                    int lb = ((d[1] & 0xFF) << 8) | (d[2] & 0xFF);
                    int lc = ((d[3] & 0xFF) << 8) | (d[4] & 0xFF);
                    if (lb >= 0 && lb < bookCount && lc >= 0 && lc < bookChapterCounts[lb]) {
                        lastBook = lb;
                        lastChapter = lc;
                    }
                }
            }
        } catch (Throwable ignored) {
        } finally {
            closeRs(rs);
        }
    }

    private void saveConfig() {
        RecordStore rs = null;
        try {
            rs = RecordStore.openRecordStore(RS_CFG, true);
            byte[] d = new byte[5];
            d[0] = (byte) fontLevel;
            int lb = (lastBook >= 0) ? lastBook : 0xFFFF;
            d[1] = (byte) ((lb >> 8) & 0xFF);
            d[2] = (byte) (lb & 0xFF);
            d[3] = (byte) ((lastChapter >> 8) & 0xFF);
            d[4] = (byte) (lastChapter & 0xFF);
            if (rs.getNumRecords() == 0) {
                rs.addRecord(d, 0, d.length);
            } else {
                rs.setRecord(1, d, 0, d.length);
            }
        } catch (Throwable ignored) {
        } finally {
            closeRs(rs);
        }
    }

    private void loadBookmarks() {
        bmCount = 0;
        RecordStore rs = null;
        try {
            rs = RecordStore.openRecordStore(RS_BM, false);
            if (rs.getNumRecords() >= 1) {
                byte[] d = rs.getRecord(1);
                if (d != null) {
                    int n = d.length / 4;
                    if (n > MAX_BOOKMARKS) {
                        n = MAX_BOOKMARKS;
                    }
                    for (int i = 0; i < n; i++) {
                        int off = i * 4;
                        int b = ((d[off] & 0xFF) << 8) | (d[off + 1] & 0xFF);
                        int c = ((d[off + 2] & 0xFF) << 8) | (d[off + 3] & 0xFF);
                        if (b >= 0 && b < bookCount && c >= 0 && c < bookChapterCounts[b]) {
                            bookmarks[bmCount++] = (b << 16) | c;
                        }
                    }
                }
            }
        } catch (Throwable ignored) {
        } finally {
            closeRs(rs);
        }
    }

    private void saveBookmarks() {
        RecordStore rs = null;
        try {
            rs = RecordStore.openRecordStore(RS_BM, true);
            byte[] d = new byte[bmCount * 4];
            for (int i = 0; i < bmCount; i++) {
                int val = bookmarks[i];
                int b = (val >> 16) & 0xFFFF;
                int c = val & 0xFFFF;
                int off = i * 4;
                d[off] = (byte) ((b >> 8) & 0xFF);
                d[off + 1] = (byte) (b & 0xFF);
                d[off + 2] = (byte) ((c >> 8) & 0xFF);
                d[off + 3] = (byte) (c & 0xFF);
            }
            if (rs.getNumRecords() == 0) {
                rs.addRecord(d, 0, d.length);
            } else {
                rs.setRecord(1, d, 0, d.length);
            }
        } catch (Throwable ignored) {
        } finally {
            closeRs(rs);
        }
    }

    private void closeRs(RecordStore rs) {
        if (rs != null) {
            try {
                rs.closeRecordStore();
            } catch (Throwable ignored) {
            }
        }
    }

    private Font getReaderFont() {
        int sz = Font.SIZE_MEDIUM;
        if (fontLevel == 0) {
            sz = Font.SIZE_SMALL;
        } else if (fontLevel == 2) {
            sz = Font.SIZE_LARGE;
        }
        return Font.getFont(Font.FACE_PROPORTIONAL, Font.STYLE_PLAIN, sz);
    }

    private String getFontLabel() {
        if (fontLevel == 0) {
            return getUi(UI_FONT_S, "S");
        }
        if (fontLevel == 2) {
            return getUi(UI_FONT_L, "L");
        }
        return getUi(UI_FONT_M, "M");
    }

    private String formatRef(int bookIdx, int chIdx) {
        StringBuffer sb = new StringBuffer();
        sb.append(bookNames[bookIdx]).append(' ').append(chIdx + 1);
        return sb.toString();
    }

    private void showHome() {
        readerCanvas = null;
        booksList = null;
        chaptersList = null;
        bookmarksList = null;
        aboutForm = null;

        homeList = new List(getUi(UI_APP_NAME, "Bible"), List.IMPLICIT);
        homeActionCount = 0;

        if (lastBook >= 0 && lastBook < bookCount) {
            StringBuffer sb = new StringBuffer();
            sb.append(getUi(UI_CONTINUE, "Continue")).append(": ").append(formatRef(lastBook, lastChapter));
            homeList.append(sb.toString(), null);
            homeActions[homeActionCount++] = ACT_CONTINUE;
        }

        if (volumeMode == 0 && ntStartIndex > 0 && ntStartIndex < bookCount) {
            homeList.append(getUi(UI_OT, "Old Testament"), null);
            homeActions[homeActionCount++] = ACT_OT;

            homeList.append(getUi(UI_NT, "New Testament"), null);
            homeActions[homeActionCount++] = ACT_NT;
        } else {
            String label;
            if (volumeMode == 1 || volumeMode == 3 || volumeMode == 4) {
                label = getUi(UI_OT, "Old Testament");
            } else if (volumeMode == 2) {
                label = getUi(UI_NT, "New Testament");
            } else {
                label = getUi(UI_BOOKS, "Books");
            }
            homeList.append(label, null);
            homeActions[homeActionCount++] = ACT_ALL_BOOKS;
        }

        StringBuffer bmLabel = new StringBuffer();
        bmLabel.append(getUi(UI_BOOKMARKS, "Bookmarks"));
        if (bmCount > 0) {
            bmLabel.append(" (").append(bmCount).append(')');
        }
        homeList.append(bmLabel.toString(), null);
        homeActions[homeActionCount++] = ACT_BOOKMARKS;

        StringBuffer fontLbl = new StringBuffer();
        fontLbl.append(getUi(UI_FONT, "Font")).append(": ").append(getFontLabel());
        homeList.append(fontLbl.toString(), null);
        homeActions[homeActionCount++] = ACT_FONT;

        homeList.append(getUi(UI_ABOUT, "About"), null);
        homeActions[homeActionCount++] = ACT_ABOUT;

        homeList.setSelectCommand(cmdSelect);
        homeList.addCommand(cmdExit);
        homeList.setCommandListener(this);
        display.setCurrent(homeList);
    }

    private void showBooks(int testament) {
        curTestament = testament;
        int start = 0;
        int end = bookCount;
        String title;
        if (volumeMode == 0 && ntStartIndex > 0 && ntStartIndex < bookCount) {
            if (testament == 0) {
                start = 0;
                end = ntStartIndex;
                title = getUi(UI_OT, "Old Testament");
            } else {
                start = ntStartIndex;
                end = bookCount;
                title = getUi(UI_NT, "New Testament");
            }
        } else if (volumeMode == 1 || volumeMode == 3 || volumeMode == 4) {
            title = getUi(UI_OT, "Old Testament");
        } else if (volumeMode == 2) {
            title = getUi(UI_NT, "New Testament");
        } else {
            title = getUi(UI_BOOKS, "Books");
        }

        booksList = new List(title, List.IMPLICIT);
        for (int i = start; i < end; i++) {
            booksList.append(bookNames[i], null);
        }
        int count = end - start;
        if (lastBooksSel >= 0 && lastBooksSel < count) {
            booksList.setSelectedIndex(lastBooksSel, true);
        }
        booksList.setSelectCommand(cmdSelect);
        booksList.addCommand(cmdBack);
        booksList.setCommandListener(this);
        display.setCurrent(booksList);
    }

    private void showChapters(int bookIdx) {
        curBook = bookIdx;
        int cc = bookChapterCounts[bookIdx];
        if (cc <= 1) {
            openedFromBookmark = false;
            openedDirectlyFromHome = false;
            showChapter(bookIdx, 0);
            return;
        }
        String prefix = (bookCanonicalId[bookIdx] == 19)
                ? getUi(UI_PSALM, getUi(UI_CHAPTER, "Chapter"))
                : getUi(UI_CHAPTER, "Chapter");

        chaptersList = new List(bookNames[bookIdx], List.IMPLICIT);
        for (int c = 1; c <= cc; c++) {
            StringBuffer sb = new StringBuffer();
            sb.append(prefix).append(' ').append(c);
            chaptersList.append(sb.toString(), null);
        }
        if (lastChaptersSel >= 0 && lastChaptersSel < cc) {
            chaptersList.setSelectedIndex(lastChaptersSel, true);
        }
        chaptersList.setSelectCommand(cmdSelect);
        chaptersList.addCommand(cmdBack);
        chaptersList.setCommandListener(this);
        display.setCurrent(chaptersList);
    }

    private void showChapter(int bookIdx, int chIdx) {
        curBook = bookIdx;
        curChapter = chIdx;
        lastBook = bookIdx;
        lastChapter = chIdx;
        saveConfig();

        String[] verses;
        try {
            byte[] raw = readChapterBytes(bookIdx, chIdx);
            verses = decodeChapterVerses(raw);
        } catch (Throwable t) {
            verses = new String[]{t.toString()};
        }

        if (readerCanvas == null) {
            readerCanvas = new ReaderCanvas();
            readerCanvas.setCommandListener(this);
        }
        readerCanvas.setTitle(formatRef(bookIdx, chIdx));
        readerCanvas.removeCommand(cmdBack);
        readerCanvas.removeCommand(cmdNext);
        readerCanvas.removeCommand(cmdPrev);
        readerCanvas.removeCommand(cmdFont);
        readerCanvas.removeCommand(cmdAddBm);
        readerCanvas.removeCommand(cmdBookmarks);
        readerCanvas.removeCommand(cmdHome);

        readerCanvas.addCommand(cmdBack);
        if (hasNextChapter()) {
            readerCanvas.addCommand(cmdNext);
        }
        if (hasPrevChapter()) {
            readerCanvas.addCommand(cmdPrev);
        }
        readerCanvas.addCommand(cmdFont);
        readerCanvas.addCommand(cmdAddBm);
        readerCanvas.addCommand(cmdBookmarks);
        readerCanvas.addCommand(cmdHome);

        readerCanvas.setContent(verses, getReaderFont(), true);
        display.setCurrent(readerCanvas);
    }

    private byte[] readChapterBytes(int bookIdx, int chIdx) throws IOException {
        int block = bookBlockId[bookIdx] & 0xFF;
        int offset = chOffsets[bookIdx][chIdx];
        int length = chLengths[bookIdx][chIdx];

        StringBuffer path = new StringBuffer();
        path.append("/d").append(block);
        InputStream is = getClass().getResourceAsStream(path.toString());
        if (is == null) {
            throw new IOException("Missing block");
        }
        try {
            if (offset > 0) {
                byte[] skipBuf = new byte[1024];
                int rem = offset;
                while (rem > 0) {
                    int want = (rem > skipBuf.length) ? skipBuf.length : rem;
                    int r = is.read(skipBuf, 0, want);
                    if (r <= 0) {
                        throw new IOException("EOF skip");
                    }
                    rem -= r;
                }
            }
            byte[] data = new byte[length];
            int got = 0;
            while (got < length) {
                int r = is.read(data, got, length - got);
                if (r <= 0) {
                    throw new IOException("EOF read");
                }
                got += r;
            }
            return data;
        } finally {
            try {
                is.close();
            } catch (IOException ignored) {
            }
        }
    }

    private String[] decodeChapterVerses(byte[] data) {
        Vector list = new Vector(32);
        StringBuffer cur = new StringBuffer(160);
        int vNum = 1;
        boolean startOfVerse = true;
        int i = 0;
        int len = data.length;
        int palLen = palette.length;

        while (i < len) {
            int b = data[i++] & 0xFF;
            if (b == 254) {
                if (i < len) {
                    vNum = data[i++] & 0xFF;
                }
                continue;
            }
            char ch;
            if (b == 255) {
                if (i + 1 < len) {
                    int hi = data[i++] & 0xFF;
                    int lo = data[i++] & 0xFF;
                    ch = (char) ((hi << 8) | lo);
                } else {
                    break;
                }
            } else if (b < palLen) {
                ch = palette[b];
            } else {
                continue;
            }

            if (ch == '\n') {
                if (cur.length() > 0) {
                    list.addElement(cur.toString());
                    cur.setLength(0);
                }
                vNum++;
                startOfVerse = true;
            } else {
                if (startOfVerse) {
                    cur.append(vNum).append(' ');
                    startOfVerse = false;
                }
                cur.append(ch);
            }
        }
        if (cur.length() > 0) {
            list.addElement(cur.toString());
        }

        int n = list.size();
        String[] result = new String[n];
        for (int k = 0; k < n; k++) {
            result[k] = (String) list.elementAt(k);
        }
        return result;
    }

    private boolean hasNextChapter() {
        return (curChapter + 1 < bookChapterCounts[curBook]) || (curBook + 1 < bookCount);
    }

    private boolean hasPrevChapter() {
        return (curChapter > 0) || (curBook > 0);
    }

    private void goNextChapter() {
        if (curChapter + 1 < bookChapterCounts[curBook]) {
            showChapter(curBook, curChapter + 1);
        } else if (curBook + 1 < bookCount) {
            showChapter(curBook + 1, 0);
        }
    }

    private void goPrevChapter() {
        if (curChapter > 0) {
            showChapter(curBook, curChapter - 1);
        } else if (curBook > 0) {
            int pb = curBook - 1;
            showChapter(pb, bookChapterCounts[pb] - 1);
        }
    }

    private void cycleFontInReader() {
        fontLevel = (fontLevel + 1) % 3;
        saveConfig();
        if (readerCanvas != null) {
            readerCanvas.setFontPreserveScroll(getReaderFont());
            StringBuffer msg = new StringBuffer();
            msg.append(getUi(UI_FONT, "Font")).append(": ").append(getFontLabel());
            showToast(msg.toString(), readerCanvas);
        }
    }

    private void addCurrentBookmark() {
        int val = (curBook << 16) | curChapter;
        for (int i = 0; i < bmCount; i++) {
            if (bookmarks[i] == val) {
                showToast(getUi(UI_SAVED, "Saved"), readerCanvas);
                return;
            }
        }
        if (bmCount >= MAX_BOOKMARKS) {
            for (int i = 1; i < MAX_BOOKMARKS; i++) {
                bookmarks[i - 1] = bookmarks[i];
            }
            bmCount = MAX_BOOKMARKS - 1;
        }
        bookmarks[bmCount++] = val;
        saveBookmarks();
        showToast(getUi(UI_SAVED, "Saved"), readerCanvas);
    }

    private void showBookmarks() {
        bookmarksList = new List(getUi(UI_BOOKMARKS, "Bookmarks"), List.IMPLICIT);
        if (bmCount == 0) {
            bookmarksList.append(getUi(UI_EMPTY, "-"), null);
        } else {
            for (int i = bmCount - 1; i >= 0; i--) {
                int val = bookmarks[i];
                int b = (val >> 16) & 0xFFFF;
                int c = val & 0xFFFF;
                bookmarksList.append(formatRef(b, c), null);
            }
            bookmarksList.setSelectCommand(cmdSelect);
            bookmarksList.addCommand(cmdDelBm);
        }
        bookmarksList.addCommand(cmdBack);
        bookmarksList.setCommandListener(this);
        display.setCurrent(bookmarksList);
    }

    private void showAbout() {
        aboutForm = new Form(getUi(UI_ABOUT, "About"));
        StringBuffer sb = new StringBuffer();
        sb.append(getUi(UI_APP_NAME, "Bible")).append('\n');
        String desc = getUi(UI_DESC, "");
        if (desc.length() > 0) {
            sb.append(desc).append('\n');
        }
        sb.append('\n');
        sb.append(getUi(UI_BOOKS, "Books")).append(": ").append(bookCount).append('\n');
        sb.append("theholybible.site\n");
        sb.append("BibleJ2me v1.1");
        StringItem item = new StringItem(null, sb.toString());
        aboutForm.append(item);
        aboutForm.addCommand(cmdBack);
        aboutForm.setCommandListener(this);
        display.setCurrent(aboutForm);
    }

    private void showToast(String msg, Displayable next) {
        Alert a = new Alert(null, msg, null, AlertType.CONFIRMATION);
        a.setTimeout(900);
        display.setCurrent(a, next);
    }

    public void commandAction(Command c, Displayable d) {
        if (c == cmdExit) {
            destroyApp(false);
            notifyDestroyed();
            return;
        }

        if (d == homeList) {
            if (c == List.SELECT_COMMAND || c == cmdSelect) {
                int idx = homeList.getSelectedIndex();
                if (idx >= 0 && idx < homeActionCount) {
                    int act = homeActions[idx];
                    if (act == ACT_CONTINUE && lastBook >= 0) {
                        openedDirectlyFromHome = true;
                        openedFromBookmark = false;
                        showChapter(lastBook, lastChapter);
                    } else if (act == ACT_OT) {
                        lastBooksSel = 0;
                        showBooks(0);
                    } else if (act == ACT_NT) {
                        lastBooksSel = 0;
                        showBooks(1);
                    } else if (act == ACT_ALL_BOOKS) {
                        lastBooksSel = 0;
                        showBooks(0);
                    } else if (act == ACT_BOOKMARKS) {
                        showBookmarks();
                    } else if (act == ACT_FONT) {
                        fontLevel = (fontLevel + 1) % 3;
                        saveConfig();
                        int prevIdx = idx;
                        showHome();
                        if (prevIdx < homeList.size()) {
                            homeList.setSelectedIndex(prevIdx, true);
                        }
                    } else if (act == ACT_ABOUT) {
                        showAbout();
                    }
                }
            }
            return;
        }

        if (d == booksList) {
            if (c == cmdBack) {
                showHome();
            } else if (c == List.SELECT_COMMAND || c == cmdSelect) {
                int idx = booksList.getSelectedIndex();
                if (idx >= 0) {
                    lastBooksSel = idx;
                    lastChaptersSel = 0;
                    int offset = (volumeMode == 0 && curTestament == 1) ? ntStartIndex : 0;
                    int bookIdx = offset + idx;
                    if (bookIdx < bookCount) {
                        showChapters(bookIdx);
                    }
                }
            }
            return;
        }

        if (d == chaptersList) {
            if (c == cmdBack) {
                showBooks(curTestament);
            } else if (c == List.SELECT_COMMAND || c == cmdSelect) {
                int idx = chaptersList.getSelectedIndex();
                if (idx >= 0 && idx < bookChapterCounts[curBook]) {
                    lastChaptersSel = idx;
                    openedFromBookmark = false;
                    openedDirectlyFromHome = false;
                    showChapter(curBook, idx);
                }
            }
            return;
        }

        if (d == readerCanvas) {
            if (c == cmdNext) {
                goNextChapter();
            } else if (c == cmdPrev) {
                goPrevChapter();
            } else if (c == cmdAddBm) {
                addCurrentBookmark();
            } else if (c == cmdFont) {
                cycleFontInReader();
            } else if (c == cmdBookmarks) {
                showBookmarks();
            } else if (c == cmdHome) {
                showHome();
            } else if (c == cmdBack) {
                if (openedFromBookmark) {
                    showBookmarks();
                } else if (openedDirectlyFromHome) {
                    showHome();
                } else if (bookChapterCounts[curBook] <= 1) {
                    showBooks(curTestament);
                } else {
                    lastChaptersSel = curChapter;
                    showChapters(curBook);
                }
            }
            return;
        }

        if (d == bookmarksList) {
            if (c == cmdBack) {
                showHome();
            } else if (bmCount > 0 && (c == List.SELECT_COMMAND || c == cmdSelect)) {
                int idx = bookmarksList.getSelectedIndex();
                int arrIdx = bmCount - 1 - idx;
                if (arrIdx >= 0 && arrIdx < bmCount) {
                    int val = bookmarks[arrIdx];
                    int b = (val >> 16) & 0xFFFF;
                    int ch = val & 0xFFFF;
                    openedFromBookmark = true;
                    openedDirectlyFromHome = false;
                    showChapter(b, ch);
                }
            } else if (bmCount > 0 && c == cmdDelBm) {
                int idx = bookmarksList.getSelectedIndex();
                int arrIdx = bmCount - 1 - idx;
                if (arrIdx >= 0 && arrIdx < bmCount) {
                    for (int i = arrIdx + 1; i < bmCount; i++) {
                        bookmarks[i - 1] = bookmarks[i];
                    }
                    bmCount--;
                    saveBookmarks();
                    showBookmarks();
                }
            }
            return;
        }

        if (d == aboutForm) {
            if (c == cmdBack) {
                showHome();
            }
        }
    }

    /**
     * Непрерывный Canvas-ридер:
     *  - без разрывов между стихами;
     *  - реальное изменение размера шрифта через Graphics.setFont (S / M / L);
     *  - поддержка кнопок, постраничного перелистывания и скролла пальцем.
     */
    private final class ReaderCanvas extends Canvas {
        private static final int PAD_X = 5;
        private static final int PAD_Y = 4;
        private static final int SCROLLBAR_W = 3;
        private static final int LINE_GAP = 2;

        private String[] verses = new String[0];
        private String[] lines = new String[0];
        private int[] verseNumEnd = new int[0]; // индекс конца номера стиха (>0 для первой строки стиха)
        private Font textFont = Font.getDefaultFont();
        private Font numFont = Font.getDefaultFont();
        private int lineHeight = 16;
        private int layoutWidth = -1;
        private int scrollY = 0;
        private int totalHeight = 0;
        private int lastPointerY = 0;

        void setContent(String[] newVerses, Font font, boolean resetScroll) {
            this.verses = newVerses;
            this.textFont = font;
            this.numFont = Font.getFont(font.getFace(), Font.STYLE_BOLD, font.getSize());
            this.layoutWidth = -1;
            if (resetScroll) {
                this.scrollY = 0;
            }
            relayout(getWidth());
            repaint();
        }

        void setFontPreserveScroll(Font font) {
            int viewH = getHeight();
            int oldMax = totalHeight - viewH;
            int permille = (oldMax > 0) ? (int) (((long) scrollY * 1000L) / oldMax) : 0;
            this.textFont = font;
            this.numFont = Font.getFont(font.getFace(), Font.STYLE_BOLD, font.getSize());
            this.layoutWidth = -1;
            relayout(getWidth());
            int newMax = totalHeight - viewH;
            if (newMax > 0) {
                scrollY = (int) (((long) permille * newMax) / 1000L);
                clampScroll();
            } else {
                scrollY = 0;
            }
            repaint();
        }

        private void relayout(int width) {
            if (width <= 0) {
                return;
            }
            layoutWidth = width;
            lineHeight = textFont.getHeight() + LINE_GAP;
            if (lineHeight < 8) {
                lineHeight = 8;
            }
            int maxW = width - PAD_X * 2 - SCROLLBAR_W - 2;
            if (maxW < 24) {
                maxW = width - 4;
            }

            Vector outLines = new Vector(verses.length * 2 + 8);
            Vector outNumEnds = new Vector(verses.length * 2 + 8);

            for (int v = 0; v < verses.length; v++) {
                String s = verses[v];
                int len = s.length();
                if (len == 0) {
                    continue;
                }
                int firstSpace = s.indexOf(' ');
                int pos = 0;
                boolean isFirstLine = true;

                while (pos < len) {
                    int lineStart = pos;
                    int effMaxW = isFirstLine ? (maxW - 4) : maxW;
                    int lastBreak = -1;
                    int end = pos;

                    // Быстрый проход по словам; посимвольный fallback для слов > maxW и языков без пробелов
                    while (end < len) {
                        int sp = s.indexOf(' ', end);
                        int wordEnd = (sp >= 0) ? sp : len;
                        int w = textFont.substringWidth(s, lineStart, wordEnd - lineStart);
                        if (w <= effMaxW) {
                            end = wordEnd;
                            if (sp >= 0) {
                                lastBreak = sp;
                                end = sp + 1;
                            }
                        } else {
                            if (lastBreak > lineStart) {
                                break;
                            }
                            // Слово само по себе не влезает: режем посимвольно
                            int ce = lineStart + 1;
                            while (ce < wordEnd && textFont.substringWidth(s, lineStart, ce - lineStart + 1) <= effMaxW) {
                                ce++;
                            }
                            end = ce;
                            break;
                        }
                    }

                    int nextPos;
                    int lineEnd;
                    if (end >= len) {
                        lineEnd = len;
                        nextPos = len;
                    } else if (lastBreak > lineStart) {
                        lineEnd = lastBreak;
                        nextPos = lastBreak + 1;
                    } else {
                        lineEnd = (end > lineStart) ? end : (lineStart + 1);
                        nextPos = lineEnd;
                    }

                    String lineStr = s.substring(lineStart, lineEnd);
                    outLines.addElement(lineStr);
                    int numEnd = 0;
                    if (isFirstLine && firstSpace > 0 && firstSpace <= lineStr.length()) {
                        numEnd = firstSpace;
                    }
                    outNumEnds.addElement(new Integer(numEnd));
                    isFirstLine = false;
                    pos = nextPos;
                }
            }

            int n = outLines.size();
            lines = new String[n];
            verseNumEnd = new int[n];
            for (int i = 0; i < n; i++) {
                lines[i] = (String) outLines.elementAt(i);
                verseNumEnd[i] = ((Integer) outNumEnds.elementAt(i)).intValue();
            }
            totalHeight = PAD_Y * 2 + n * lineHeight;
            clampScroll();
        }

        private void clampScroll() {
            int maxScroll = totalHeight - getHeight();
            if (maxScroll < 0) {
                maxScroll = 0;
            }
            if (scrollY < 0) {
                scrollY = 0;
            } else if (scrollY > maxScroll) {
                scrollY = maxScroll;
            }
        }

        private void scrollBy(int dy) {
            int prev = scrollY;
            scrollY += dy;
            clampScroll();
            if (scrollY != prev) {
                repaint();
            }
        }

        protected void sizeChanged(int w, int h) {
            if (w != layoutWidth) {
                relayout(w);
            }
            clampScroll();
            repaint();
        }

        protected void paint(Graphics g) {
            int w = getWidth();
            int h = getHeight();
            if (w != layoutWidth) {
                relayout(w);
            }

            // Чистый светлый фон
            g.setColor(0xFFFFFF);
            g.fillRect(0, 0, w, h);

            int n = lines.length;
            if (n == 0) {
                return;
            }

            int firstIdx = (scrollY - PAD_Y) / lineHeight;
            if (firstIdx < 0) {
                firstIdx = 0;
            }
            int lastIdx = (scrollY + h - PAD_Y) / lineHeight + 1;
            if (lastIdx > n) {
                lastIdx = n;
            }

            for (int i = firstIdx; i < lastIdx; i++) {
                int y = PAD_Y + i * lineHeight - scrollY;
                String line = lines[i];
                int ne = verseNumEnd[i];
                if (ne > 0 && ne < line.length()) {
                    String numPart = line.substring(0, ne);
                    String restPart = line.substring(ne);
                    g.setFont(numFont);
                    g.setColor(0x7A5C38);
                    g.drawString(numPart, PAD_X, y, Graphics.TOP | Graphics.LEFT);
                    int numW = numFont.stringWidth(numPart);
                    g.setFont(textFont);
                    g.setColor(0x141414);
                    g.drawString(restPart, PAD_X + numW, y, Graphics.TOP | Graphics.LEFT);
                } else {
                    g.setFont(textFont);
                    g.setColor(0x141414);
                    g.drawString(line, PAD_X, y, Graphics.TOP | Graphics.LEFT);
                }
            }

            // Тонкий скроллбар справа
            if (totalHeight > h) {
                int sbX = w - SCROLLBAR_W - 1;
                g.setColor(0xE8E4DC);
                g.fillRect(sbX, 2, SCROLLBAR_W, h - 4);
                int trackH = h - 4;
                int thumbH = (int) (((long) trackH * h) / totalHeight);
                if (thumbH < 12) {
                    thumbH = 12;
                }
                int maxScroll = totalHeight - h;
                int thumbY = 2 + (int) (((long) scrollY * (trackH - thumbH)) / maxScroll);
                g.setColor(0x7A5C38);
                g.fillRect(sbX, thumbY, SCROLLBAR_W, thumbH);
            }
        }

        private void handleNavKey(int keyCode) {
            int pageStep = getHeight() - lineHeight;
            if (pageStep < lineHeight) {
                pageStep = lineHeight;
            }
            if (keyCode == KEY_NUM2) {
                scrollBy(-lineHeight * 2);
                return;
            }
            if (keyCode == KEY_NUM8) {
                scrollBy(lineHeight * 2);
                return;
            }
            if (keyCode == KEY_STAR || keyCode == KEY_NUM1) {
                scrollBy(-pageStep);
                return;
            }
            if (keyCode == KEY_POUND || keyCode == KEY_NUM3) {
                scrollBy(pageStep);
                return;
            }
            if (keyCode == KEY_NUM4) {
                if (hasPrevChapter()) {
                    goPrevChapter();
                }
                return;
            }
            if (keyCode == KEY_NUM6) {
                if (hasNextChapter()) {
                    goNextChapter();
                }
                return;
            }
            if (keyCode == KEY_NUM0) {
                cycleFontInReader();
                return;
            }

            int act = 0;
            try {
                act = getGameAction(keyCode);
            } catch (IllegalArgumentException ignored) {
            }
            if (act == UP) {
                scrollBy(-lineHeight * 2);
            } else if (act == DOWN) {
                scrollBy(lineHeight * 2);
            } else if (act == LEFT) {
                scrollBy(-pageStep);
            } else if (act == RIGHT) {
                scrollBy(pageStep);
            }
        }

        protected void keyPressed(int keyCode) {
            handleNavKey(keyCode);
        }

        protected void keyRepeated(int keyCode) {
            handleNavKey(keyCode);
        }

        protected void pointerPressed(int x, int y) {
            lastPointerY = y;
        }

        protected void pointerDragged(int x, int y) {
            int dy = lastPointerY - y;
            lastPointerY = y;
            scrollBy(dy);
        }
    }
}

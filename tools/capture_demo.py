"""捕获七个真实 Tkinter 页面，生成无第三方依赖的 PNG 截图。"""

import ctypes
import struct
import tempfile
import time
import zlib
from ctypes import wintypes
from pathlib import Path

from demo_app import seed_demo_data

from database.db import get_connection, init_db
from ui.app import create_main_window


class BitmapInfoHeader(ctypes.Structure):
    """Windows 32 位位图信息头。"""

    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BitmapInfo(ctypes.Structure):
    """GetDIBits 使用的位图信息。"""

    _fields_ = [("bmiHeader", BitmapInfoHeader), ("bmiColors", wintypes.DWORD * 3)]


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    """建立一个带长度和校验值的 PNG 数据块。"""
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)


def capture_window(window, target_path: Path) -> None:
    """使用 Windows GDI 捕获当前 Tk 窗口并写成 PNG。"""
    hwnd = window.winfo_id()
    rectangle = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rectangle))
    width = rectangle.right - rectangle.left
    height = rectangle.bottom - rectangle.top

    window_dc = ctypes.windll.user32.GetWindowDC(hwnd)
    memory_dc = ctypes.windll.gdi32.CreateCompatibleDC(window_dc)
    bitmap = ctypes.windll.gdi32.CreateCompatibleBitmap(window_dc, width, height)
    old_bitmap = ctypes.windll.gdi32.SelectObject(memory_dc, bitmap)
    try:
        if not ctypes.windll.user32.PrintWindow(hwnd, memory_dc, 2):
            raise RuntimeError("Windows 未能捕获应用窗口。")
        info = BitmapInfo()
        info.bmiHeader.biSize = ctypes.sizeof(BitmapInfoHeader)
        info.bmiHeader.biWidth = width
        info.bmiHeader.biHeight = height
        info.bmiHeader.biPlanes = 1
        info.bmiHeader.biBitCount = 32
        info.bmiHeader.biCompression = 0
        raw_buffer = ctypes.create_string_buffer(width * height * 4)
        copied = ctypes.windll.gdi32.GetDIBits(memory_dc, bitmap, 0, height, raw_buffer, ctypes.byref(info), 0)
        if copied != height:
            raise RuntimeError("Windows 返回的截图行数不完整。")

        raw = raw_buffer.raw
        scanlines = bytearray()
        row_size = width * 4
        for row_index in range(height - 1, -1, -1):
            source = raw[row_index * row_size:(row_index + 1) * row_size]
            rgba = bytearray(row_size)
            for offset in range(0, row_size, 4):
                blue, green, red, alpha = source[offset:offset + 4]
                rgba[offset:offset + 4] = bytes((red, green, blue, alpha or 255))
            scanlines.append(0)
            scanlines.extend(rgba)

        png = b"\x89PNG\r\n\x1a\n"
        png += _png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        png += _png_chunk(b"IDAT", zlib.compress(bytes(scanlines), 6))
        png += _png_chunk(b"IEND", b"")
        target_path.write_bytes(png)
    finally:
        ctypes.windll.gdi32.SelectObject(memory_dc, old_bitmap)
        ctypes.windll.gdi32.DeleteObject(bitmap)
        ctypes.windll.gdi32.DeleteDC(memory_dc)
        ctypes.windll.user32.ReleaseDC(hwnd, window_dc)


def main() -> None:
    """依次切换七页并把当前真实运行画面保存到 screenshots。"""
    output_directory = Path(__file__).resolve().parents[1] / "screenshots"
    output_directory.mkdir(exist_ok=True)
    page_files = {
        "首页": "01_home.png",
        "学生管理": "02_students.png",
        "项目管理": "03_projects.png",
        "选题管理": "04_enrollments.png",
        "任务管理": "05_tasks.png",
        "成绩管理": "06_grades.png",
        "统计分析": "07_statistics.png",
    }
    with tempfile.TemporaryDirectory() as temp_directory:
        connection = get_connection(Path(temp_directory) / "screenshots.db")
        init_db(connection)
        seed_demo_data(connection)
        window = create_main_window(connection)
        window.geometry("1280x800+30+30")
        window.attributes("-topmost", True)
        window.update()
        time.sleep(0.3)
        for page_name, file_name in page_files.items():
            window.show_page(page_name)
            window.update()
            time.sleep(0.15)
            capture_window(window, output_directory / file_name)
        window.destroy()
        connection.close()
    print(f"saved {len(page_files)} screenshots to {output_directory}")


if __name__ == "__main__":
    main()

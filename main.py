"""
Entry point.

Run modes:
  python main.py            -> desktop window (pywebview) bound to 127.0.0.1
  python main.py --lan      -> same, but server also reachable from other
                                devices on the same WiFi at http://<your-ip>:8765
  python main.py --server-only  -> just run the API/web server, no window
                                    (useful once this is deployed on real hosting)
"""
import sys
import threading
import time
import webbrowser

REQUIRED = ["fastapi", "uvicorn", "requests", "pydantic"]
OPTIONAL = {"pywebview": "หน้าต่างเดสก์ท็อป (ไม่มีก็ยังใช้งานผ่าน browser ได้)",
            "PIL": "รูปย่อ (thumbnail) ในหน้าประวัติ"}


def check_dependencies() -> list[str]:
    missing = []
    for pkg in REQUIRED:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    return missing


def show_install_help(missing: list[str]) -> None:
    cmd = f"pip install {' '.join(missing)}"
    message = (
        "ยังไม่ได้ติดตั้งไลบรารีที่จำเป็น:\n\n"
        + "\n".join(f"  - {m}" for m in missing)
        + f"\n\nรันคำสั่งนี้แล้วเปิดโปรแกรมใหม่:\n\n  {cmd}\n"
    )
    print(message)
    # Try to also show a copyable window if tkinter is available — most
    # Windows/Mac Python installs have it even before other deps are installed.
    try:
        import tkinter as tk

        root = tk.Tk()
        root.title("ต้องติดตั้งไลบรารีก่อน")
        root.geometry("520x260")
        tk.Label(root, text="ยังไม่ได้ติดตั้งไลบรารีที่จำเป็น:", font=("Segoe UI", 11, "bold")).pack(
            pady=(16, 4)
        )
        entry = tk.Entry(root, font=("Consolas", 11), justify="center")
        entry.insert(0, cmd)
        entry.pack(pady=8, padx=16, fill="x")
        entry.select_range(0, "end")

        def copy():
            root.clipboard_clear()
            root.clipboard_append(cmd)

        tk.Button(root, text="คัดลอกคำสั่ง", command=copy).pack(pady=4)
        tk.Label(
            root,
            text="วางคำสั่งนี้ใน terminal แล้วรัน python main.py ใหม่อีกครั้ง",
            wraplength=460,
        ).pack(pady=12)
        root.mainloop()
    except Exception:
        pass  # tkinter itself missing — the printed message above is the fallback


def run_server(host: str, port: int):
    import uvicorn
    from backend.server import app

    uvicorn.run(app, host=host, port=port, log_level="warning")


def main():
    missing = check_dependencies()
    if missing:
        show_install_help(missing)
        sys.exit(1)

    from backend.config import DEFAULT_PORT, LAN_HOST, LOCAL_HOST
    from backend.core import settings_store

    server_only = "--server-only" in sys.argv
    lan_flag = "--lan" in sys.argv or settings_store.get("lan_access", False)
    host = LAN_HOST if lan_flag else LOCAL_HOST
    port = DEFAULT_PORT
    url = f"http://{'127.0.0.1' if lan_flag else host}:{port}"

    if server_only:
        run_server(host, port)
        return

    server_thread = threading.Thread(target=run_server, args=(host, port), daemon=True)
    server_thread.start()
    time.sleep(0.6)  # give uvicorn a moment to bind before pointing a window at it

    try:
        import webview
    except ImportError:
        print(f"ไม่พบ pywebview — เปิดผ่าน browser แทนที่ {url}")
        webbrowser.open(url)
        server_thread.join()
        return

    if lan_flag:
        import socket

        try:
            lan_ip = socket.gethostbyname(socket.gethostname())
            print(f"เปิดใช้งานผ่านมือถือ/แท็บเล็ตในวง WiFi เดียวกันได้ที่: http://{lan_ip}:{port}")
        except Exception:
            pass

    window = webview.create_window("Thai AI Image Generator", url, width=1280, height=860, min_size=(960, 640))
    webview.start()


if __name__ == "__main__":
    main()

"""Собирает учебник одним файлом Py-Reference.exe: справочник Library и весь сайт вместе с Pyodide.

Почему не как в учебнике Си (выложить файлы и открыть index.html): Python в браузере работает в модульном
воркере и загружает WebAssembly через fetch, а страницам file:// браузер это запрещает. Поэтому внутри exe —
маленький HTTP-сервер на C#: отдаёт зашитые файлы только этому компьютеру (127.0.0.1) и открывает справочник
в браузере по умолчанию. На диск ничего не пишет. Работает, пока открыто его окно; закрыли окно — сервер
остановлен. Интернет и установленный Python не нужны. Программ сервер НЕ выполняет (/api/* нет), поэтому
примеры только для настоящего Python (PyTorch, 3.15) в exe не запускаются — для них server.py из исходников.

Запуск:  python tools/make_exe.py [ВЫХОД.exe]      (по умолчанию dist/Py-Reference.exe, около 68 МБ)
Перед этим: python build.py — в exe попадает готовый web/content.js.
Ключ самого exe --no-browser: не открывать браузер (для проверки).
ЧИТАЕТ web/ (кроме tests); ПИШЕТ exe и временный .cs (удаляется). Ошибка компиляции — выход с её текстом.
"""
import datetime
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
# Компилятор .NET Framework 4 есть в каждой Windows 10/11.
CSC = [pathlib.Path(rf"C:\Windows\Microsoft.NET\{d}\v4.0.30319\csc.exe") for d in ("Framework64", "Framework")]

# Программа exe (синтаксис C# 5). Ресурс «f:путь» — один файл сайта.
CS = r'''
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.MemoryMappedFiles;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Python Library Reference and Tutorial")]
[assembly: AssemblyDescription("Python Library Reference and Tutorial, files of {stamp}")]

static class Program
{
    static readonly Assembly Asm = Assembly.GetExecutingAssembly();
    static readonly HashSet<string> Names = new HashSet<string>(Asm.GetManifestResourceNames());
    static int port;

    static void OpenBrowser()
    {
        ProcessStartInfo psi = new ProcessStartInfo("http://127.0.0.1:" + port + "/#/ref");
        psi.UseShellExecute = true;
        Process.Start(psi);
    }

    // Тип содержимого: без верных типов .mjs и .wasm браузер не загрузит Pyodide.
    static string Mime(string name)
    {
        switch (Path.GetExtension(name).ToLowerInvariant())
        {
            case ".html": return "text/html; charset=utf-8";
            case ".js": case ".mjs": return "text/javascript; charset=utf-8";
            case ".css": return "text/css; charset=utf-8";
            case ".json": return "application/json";
            case ".wasm": return "application/wasm";
            case ".zip": return "application/zip";
            case ".png": return "image/png";
            case ".py": case ".md": case ".txt": case ".csv": return "text/plain; charset=utf-8";
            default: return "application/octet-stream";
        }
    }

    static void Send(NetworkStream net, string status, string mime, Stream body, bool head)
    {
        string h = "HTTP/1.1 " + status + "\r\nContent-Type: " + mime + "\r\nContent-Length: " + body.Length +
                   "\r\nCache-Control: no-cache\r\nConnection: close\r\n\r\n";
        byte[] b = Encoding.ASCII.GetBytes(h);
        net.Write(b, 0, b.Length);
        if (!head) body.CopyTo(net);
    }

    // Один запрос — одно соединение и один поток. Обрыв со стороны браузера — не ошибка.
    static void Serve(object state)
    {
        try
        {
            using (TcpClient client = (TcpClient)state)
            {
                client.ReceiveTimeout = 15000;
                client.SendTimeout = 60000;
                using (NetworkStream net = client.GetStream())
                {
                    StreamReader reader = new StreamReader(net, Encoding.ASCII);
                    string[] req = (reader.ReadLine() ?? "").Split(' ');
                    string line, host = "";
                    while (!string.IsNullOrEmpty(line = reader.ReadLine()))
                        if (line.StartsWith("Host:", StringComparison.OrdinalIgnoreCase)) host = line.Substring(5).Trim();
                    if (req.Length < 3) return;
                    bool head = req[0] == "HEAD";
                    // Чужое имя в Host — подмена DNS со стороны какого-то сайта: не отвечаем содержимым.
                    bool ok = (head || req[0] == "GET") && (host == "127.0.0.1:" + port || host == "localhost:" + port);
                    string path = Uri.UnescapeDataString(req[1].Split('?')[0]).TrimStart('/');
                    if (path == "") path = "index.html";
                    // Отдаются только зашитые ресурсы: до файлов диска этот сервер не дотягивается.
                    if (ok && Names.Contains("f:" + path))
                        using (Stream s = Asm.GetManifestResourceStream("f:" + path)) Send(net, "200 OK", Mime(path), s, head);
                    else
                        Send(net, ok ? "404 Not Found" : "403 Forbidden", "text/plain",
                             new MemoryStream(Encoding.ASCII.GetBytes("not available")), head);
                }
            }
        }
        catch (IOException) { }
        catch (SocketException) { }
        catch (ObjectDisposedException) { }
    }

    // Порт по возможности постоянный: к нему привязаны прогресс и тема (localStorage браузера).
    static TcpListener Listen()
    {
        for (port = 8780; port < 8800; port++)
        {
            try
            {
                TcpListener l = new TcpListener(IPAddress.Loopback, port);
                l.ExclusiveAddressUse = true;
                l.Start(128);
                return l;
            }
            catch (SocketException) { }
        }
        throw new Exception("ports 8780-8799 are busy");
    }

    static Form Window()
    {
        Form f = new Form();
        f.Text = "Python Reference";
        f.Font = new Font("Segoe UI", 10f);
        f.AutoScaleMode = AutoScaleMode.Font;
        f.ClientSize = new Size(430, 150);
        f.FormBorderStyle = FormBorderStyle.FixedSingle;
        f.MaximizeBox = false;
        f.StartPosition = FormStartPosition.CenterScreen;
        Label l = new Label();
        l.Text = "The reference is open in your browser.\nKeep this window while you read; closing it stops the reference.\n\n" +
                 "Справочник открыт в браузере. Не закрывайте это окно, пока читаете.";
        l.SetBounds(14, 10, 404, 90);
        Button b = new Button();
        b.Text = "Open again";
        b.SetBounds(14, 106, 130, 32);
        b.Click += delegate { OpenBrowser(); };
        f.Controls.Add(l);
        f.Controls.Add(b);
        return f;
    }

    [STAThread]
    static void Main(string[] args)
    {
        bool browser = Array.IndexOf(args, "--no-browser") < 0;
        try
        {
            // Общая память с номером порта: второй запуск видит её, открывает ту же страницу и выходит.
            MemoryMappedFile shared;
            try { shared = MemoryMappedFile.CreateNew("Local\\Py-Reference-port", 4); }
            catch (IOException)
            {
                using (MemoryMappedFile m = MemoryMappedFile.OpenExisting("Local\\Py-Reference-port"))
                using (MemoryMappedViewAccessor v = m.CreateViewAccessor()) port = v.ReadInt32(0);
                if (browser && port != 0) OpenBrowser();
                return;
            }
            using (shared)
            {
                TcpListener listener = Listen();
                using (MemoryMappedViewAccessor v = shared.CreateViewAccessor()) v.Write(0, port);
                Thread accept = new Thread(delegate()
                {
                    try
                    {
                        while (true)
                        {
                            Thread t = new Thread(Serve);
                            t.IsBackground = true;
                            t.Start(listener.AcceptTcpClient());
                        }
                    }
                    catch (SocketException) { }          // listener.Stop() при закрытии окна
                    catch (ObjectDisposedException) { }
                });
                accept.IsBackground = true;
                accept.Start();
                if (browser) OpenBrowser();
                Application.EnableVisualStyles();
                Application.Run(Window());
                listener.Stop();
            }
        }
        catch (Exception e)
        {
            MessageBox.Show("Не удалось открыть справочник / Cannot open the reference:\n" + e.Message,
                            "Python Reference", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
'''


def main():
    """Собирает exe из web/ и печатает его размер и число файлов."""
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "dist" / "Py-Reference.exe").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    csc = next((c for c in CSC if c.is_file()), None)
    if not csc:
        raise SystemExit("нет компилятора .NET Framework 4 (csc.exe) в C:\\Windows\\Microsoft.NET")
    files = [(p, p.relative_to(WEB).as_posix()) for p in sorted(WEB.rglob("*"))
             if p.is_file() and p.relative_to(WEB).parts[0] != "tests" and "__pycache__" not in p.parts]
    stamp = datetime.datetime.fromtimestamp(max(p.stat().st_mtime for p, _ in files)).strftime("%d.%m.%Y %H:%M")
    with tempfile.TemporaryDirectory() as tmp:
        cs = pathlib.Path(tmp) / "Page.cs"
        cs.write_text(CS.replace("{stamp}", stamp), encoding="utf-8-sig")   # BOM: иначе csc портит кириллицу
        cmd = [str(csc), "/nologo", "/target:winexe", "/optimize+", f"/out:{out}",
               "/reference:System.Windows.Forms.dll", "/reference:System.Drawing.dll", "/reference:System.Core.dll"]
        cmd += [f"/resource:{p},f:{n}" for p, n in files] + [str(cs)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="cp866", errors="replace")
        if r.returncode:
            raise SystemExit("csc: " + r.stdout + r.stderr)
    print(f"-> {out}: {out.stat().st_size} байт, файлов {len(files)}, от {stamp}")


if __name__ == "__main__":
    main()

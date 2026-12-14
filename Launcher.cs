using System;
using System.IO;
using System.Reflection;
using System.Diagnostics;
[assembly: AssemblyTitle("KC Wallpaper Scaler")]
[assembly: AssemblyProduct("KC Wallpaper Scaler")]
[assembly: AssemblyCompany("Kamuy Café")]
[assembly: AssemblyCopyright("© 2026 Kamuy Café")]
[assembly: AssemblyVersion("2.0.0.0")]
[assembly: AssemblyFileVersion("2.0.0.0")]
class Launcher {
    [STAThread] static int Main() {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        var start = new ProcessStartInfo(Path.Combine(root, @"runtime\pythonw.exe"), "-B -E -s -m kc_scale");
        start.UseShellExecute = false;
        start.WorkingDirectory = root;
        start.EnvironmentVariables.Remove("PYTHONPATH");
        start.EnvironmentVariables.Remove("PYTHONHOME");
        start.EnvironmentVariables.Remove("KC_INTERNAL_COMPONENT_CATALOG");
        if (!Directory.Exists(Path.Combine(root, @"runtime\Lib\site-packages\kc-qt"))) {
            start.FileName = Path.Combine(root, @"runtime\python.exe");
            start.Arguments = "-IB preparar_qt.py";
            using (var setup = Process.Start(start)) {
                setup.WaitForExit();
                if (setup.ExitCode != 0) return setup.ExitCode;
            }
            start.FileName = Path.Combine(root, @"runtime\pythonw.exe");
            start.Arguments = "-B -E -s -m kc_scale";
        }
        using (var app = Process.Start(start)) {
            app.WaitForExit();
            return app.ExitCode;
        }
    }
}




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
        using (var app = Process.Start(start)) {
            app.WaitForExit();
            return app.ExitCode;
        }
    }
}



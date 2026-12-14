using System;
using System.IO;
using System.Reflection;
using System.Diagnostics;
using System.Drawing;
using System.Net;
using System.Text;
using System.Windows.Forms;
using System.Threading.Tasks;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;

[assembly: AssemblyTitle("KC Wallpaper Scaler")]
[assembly: AssemblyProduct("KC Wallpaper Scaler")]
[assembly: AssemblyCompany("Kamuy Café")]
[assembly: AssemblyCopyright("© 2026 Kamuy Café")]
[assembly: AssemblyVersion("2.0.2.0")]
[assembly: AssemblyFileVersion("2.0.2.0")]

class DependencySetup : Form {
    const string Title = "KC Wallpaper Scaler";
    const string VCsha = "7ACA0477C32519E54D888102ECF02495C8C05F83D61858A73BF75958DDC29835";
    const string VCurl = "https://download.visualstudio.microsoft.com/download/pr/abe25094-a33b-4d5d-8ada-f9e2e1bdd7a0/"+VCsha+"/VC_redist.x64.exe";
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static string Local(string name) { return Path.Combine(Root,name); }
    static bool NeedsVC() {
        foreach(string file in new[]{"msvcp140","msvcp140_1","msvcp140_2","vcruntime140","vcruntime140_1"}) {
            string dll = Path.Combine(Environment.SystemDirectory,file+".dll");
            if (!File.Exists(dll)) return true;
            var v = FileVersionInfo.GetVersionInfo(dll);
            if (new Version(v.FileMajorPart,v.FileMinorPart,v.FileBuildPart,v.FilePrivatePart)
                    < new Version(14,44,35211,0)) return true;
        }
        return false;
    }
    static bool NeedsQt() {
        string qt=Local(@"runtime\Lib\site-packages\kc-qt");
        foreach(string file in new[]{"PySide6/QtCore.pyd","PySide6/QtGui.pyd","PySide6/QtWidgets.pyd","PySide6/QtSvg.pyd",
            "PySide6/Qt6Core.dll","PySide6/Qt6Gui.dll","PySide6/Qt6Widgets.dll","PySide6/Qt6Svg.dll","PySide6/pyside6.abi3.dll",
            "PySide6/__init__.py","shiboken6/__init__.py","shiboken6/Shiboken.pyd","shiboken6/shiboken6.abi3.dll",
            "PySide6/plugins/platforms/qwindows.dll","PySide6/plugins/imageformats/qsvg.dll","PySide6/plugins/iconengines/qsvgicon.dll"})
            if (!File.Exists(Path.Combine(qt,file))) return true;
        return false;
    }
    static ProcessStartInfo Python(string args) {
        var p = new ProcessStartInfo(Local(@"runtime\python.exe"),args);
        p.UseShellExecute=false; p.CreateNoWindow=true; p.WorkingDirectory=Root;
        foreach(string key in new[]{"PYTHONPATH","PYTHONHOME","KC_INTERNAL_COMPONENT_CATALOG"})
            p.EnvironmentVariables.Remove(key);
        p.RedirectStandardError=true;
        p.StandardErrorEncoding=Encoding.UTF8;
        return p;
    }
    static void Error(string reason) {
        MessageBox.Show(reason,Title,MessageBoxButtons.OK,MessageBoxIcon.Error);
    }
    [STAThread] static int Main(string[] args) {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        try {
            if(!Environment.Is64BitOperatingSystem) throw new Exception("Requer Windows x64.");
            if(args.Length==1 && args[0]=="--desktop-shortcut") {
                SaveShortcut(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory));
                return 0;
            }
            if(NeedsVC() || NeedsQt()){
                using(var setup=new DependencySetup()) if(setup.ShowDialog()!=DialogResult.OK) return 1;
            }
            return 0;
        } catch(Exception e) { Error(e.Message); return 2; }
    }
    readonly bool vc=NeedsVC(),qt=NeedsQt(),local=Directory.Exists(Local("wheels"));
    readonly Label status=new Label();
    readonly ProgressBar bar=new ProgressBar();
    readonly Button install=new Button(),cancel=new Button();
    readonly CheckBox shortcut = new CheckBox();
    bool busy;
    Label Caption(string text,int x,int y,int w,int h) {
        var label=new Label {Text=text,Left=x,Top=y,Width=w,Height=h,ForeColor=Color.White,UseMnemonic=false};
        Controls.Add(label); return label;
    }
    DependencySetup() {
        Font=new Font("Segoe UI",10);
        AutoScaleMode=AutoScaleMode.Dpi;
        AutoScaleDimensions=new SizeF(96,96);
        Text=Title; BackColor=Color.FromArgb(16,23,34);
        FormBorderStyle=FormBorderStyle.FixedDialog; MaximizeBox=false; MinimizeBox=true;
        StartPosition=FormStartPosition.CenterScreen; ClientSize=new Size(550,375);
        Icon=new Icon(Local(@"assets\V2.ico"));
        var logo=new PictureBox {Left=22,Top=17,Width=54,Height=54,SizeMode=PictureBoxSizeMode.Zoom,Image=Image.FromFile(Local(@"assets\V2.png"))};
        Controls.Add(logo);
        Caption(Title,88,25,440,40).Font=new Font("Segoe UI",17,FontStyle.Bold);
        Caption("Instalar os componentes necessários para abrir o editor?",24,87,508,33);
        string list=(vc?"• Microsoft Visual C++ x64 · 18,9 MB · pode solicitar permissão\n":"")
            +(qt?(local?"• Qt 6.12.1 · arquivos locais da pasta wheels":"• Qt 6.12.1 · 83,2 MB · PyPI (Python Package Index)"):"");
        Caption(list,24,124,508,56);
        status.SetBounds(24,186,505,42);status.Text="Os recursos de IA são opcionais e instalados separadamente.";
        status.ForeColor=Color.FromArgb(193,212,236);status.UseMnemonic=false; Controls.Add(status);
        bar.SetBounds(25,232,500,12);Controls.Add(bar);
        shortcut.Text="Criar atalho na Área de Trabalho";
        shortcut.ForeColor=Color.White;
        shortcut.SetBounds(24,255,500,32);
        Controls.Add(shortcut);
        int left=211;
        foreach(var b in new[]{cancel,install}) {
            b.SetBounds(left,306,152,43);left+=162;
            b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=0;
            b.ForeColor=Color.White;b.BackColor=b==install?Color.FromArgb(40,101,165):Color.FromArgb(37,59,85);
            Controls.Add(b);
        }
        install.Text="Instalar e abrir";cancel.Text="Agora não";
        cancel.DialogResult=DialogResult.Cancel;CancelButton=cancel;
        install.Click+=Install;
        FormClosing+=(sender,e)=>{if(busy && e.CloseReason==CloseReason.UserClosing)e.Cancel=true;};
    }
    static void SaveShortcut(string desktop) {
        if (String.IsNullOrWhiteSpace(desktop) || !Directory.Exists(desktop))
            throw new DirectoryNotFoundException("Área de Trabalho indisponível.");
        string target=Local("Iniciar.cmd"), icon=Local(@"assets\V2.ico");
        if (!File.Exists(target) || !File.Exists(icon))
            throw new FileNotFoundException("Iniciar.cmd ou V2.ico ausente.");
        string path=Path.Combine(desktop,Title+".lnk");
        if (File.Exists(path))
            throw new IOException("Já existe um atalho com esse nome. Ele foi preservado.");
        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell",true));
        dynamic link=shell.CreateShortcut(path);
        link.TargetPath=target;
        link.WorkingDirectory=Root;
        link.IconLocation=icon+",0";
        link.Description=Title;
        link.Save();
        if (!File.Exists(path)) throw new IOException("O Windows não salvou o atalho.");
    }
    void Report(int value,string text) {
        BeginInvoke((Action)(()=>{bar.Value=Math.Min(value,100);status.Text=text;}));
    }
    async void Install(object sender,EventArgs args) {
        if(busy)return;
        busy=true;shortcut.Enabled=install.Enabled=cancel.Enabled=false;
        try {
            await Task.Run((Action)(()=>{
                if(vc && NeedsVC()) InstallVC();
                if(qt && NeedsQt()) InstallQt();
                if(NeedsVC() || NeedsQt()) throw new Exception("Instalação incompleta. Confira as dependências em README.md.");
            }));
            if(shortcut.Checked) try {
                SaveShortcut(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory));
            } catch(Exception ex) {
                MessageBox.Show(this,"Preparação concluída. Não foi possível criar o atalho.\n"+ex.Message,
                                Title,MessageBoxButtons.OK,MessageBoxIcon.Warning);
            }
            busy=false;DialogResult=DialogResult.OK;
        }catch(Exception e){
            busy=false;status.Text="A instalação não foi concluída.";Error(e.Message);
            shortcut.Enabled=install.Enabled=cancel.Enabled=true;
        }
    }
    internal static void VerifyVC(string file) {
        using(var sha=SHA256.Create())
        using(var stream=File.OpenRead(file))
            if(BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","")!=VCsha)
                throw new InvalidDataException("SHA-256 inválido para Visual C++.");
        using(var cert=new X509Certificate2(X509Certificate.CreateFromSignedFile(file))) {
            if(cert.GetNameInfo(X509NameType.SimpleName,false)!="Microsoft Corporation")
                throw new InvalidDataException("Assinante Microsoft não reconhecido.");
        }
    }
    void InstallVC() {
        string dir=Path.Combine(Path.GetTempPath(),"kc-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        string file=Path.Combine(dir,"VC_redist.x64.exe");
        try {
            Report(0,"Baixando Visual C++ da Microsoft…");
            var req=(HttpWebRequest)WebRequest.Create(VCurl);
            req.AllowAutoRedirect=false;req.Timeout=45000;req.ReadWriteTimeout=45000;
            using(var resp=(HttpWebResponse)req.GetResponse())
            using(var input=resp.GetResponseStream())
            using(var output=new FileStream(file,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                if(resp.StatusCode!=HttpStatusCode.OK)throw new IOException("Microsoft HTTP "+(int)resp.StatusCode);
                byte[] buf=new byte[131072];int n,total=0;
                while((n=input.Read(buf,0,buf.Length))>0){
                    total+=n;
                    if(total>18863152)throw new InvalidDataException("Visual C++ excedeu o tamanho esperado.");
                    output.Write(buf,0,n);
                    Report(total*(qt?17:90)/18863152,"Baixando Visual C++ da Microsoft…");
                }
            }
            VerifyVC(file);
            Report(qt?18:95,"Siga as instruções do instalador oficial da Microsoft.");
            var start=new ProcessStartInfo(file,"/install /norestart"){UseShellExecute=true,WorkingDirectory=dir};
            using(var proc=Process.Start(start)){
                proc.WaitForExit();
                if(proc.ExitCode==3010)throw new Exception("Reinicie o Windows para concluir o Visual C++ e abra novamente o programa.");
                if(proc.ExitCode!=0)throw new Exception("Visual C++ interrompido. Código "+proc.ExitCode);
            }
            if(NeedsVC())throw new Exception("Visual C++ x64 não detectado. Verifique a instalação oficial.");
        } finally {
            if(File.Exists(file)) File.Delete(file);
            if(Directory.GetFileSystemEntries(dir).Length==0)Directory.Delete(dir);
        }
    }
    void InstallQt() {
        int offset=vc?20:0;
        string message=local?"Verificando Qt local…":"Baixando e verificando Qt…";
        Report(offset,message);
        var start=Python("-IB -u -X utf8 preparar_qt.py --gui"+(local?" --local":""));
        start.RedirectStandardOutput=true;start.StandardOutputEncoding=Encoding.UTF8;
        using(var p=Process.Start(start)){
            var errors=p.StandardError.ReadToEndAsync();
            string line;var notes=new StringBuilder();
            while((line=p.StandardOutput.ReadLine())!=null){
                int v;
                if(line.StartsWith("PROGRESS ") && int.TryParse(line.Substring(9),out v))
                    Report(offset+(100-offset)*v/100,message+" "+v+"%");
                else notes.AppendLine(line);
            }
            p.WaitForExit();
            if(p.ExitCode!=0)throw new Exception("Qt · código "+p.ExitCode+"\n"+notes+errors.Result);
        }
    }
}

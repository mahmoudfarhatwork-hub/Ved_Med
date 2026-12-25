import { useEffect, useMemo, useState } from 'react';
import { api } from './api';

type Mode = 'data' | 'fresh';
type Target = {
  ip_address: string;
  hostname: string;
  api_port: number;
  ca_sha256: string;
  verification_code: string;
};
type MigrationStatus = {
  production: boolean;
  receiver_prepared: boolean;
  receiver_processing: boolean;
  pending_restore: boolean;
  server_database: string;
  can_manage: boolean;
};

function psQuote(value: string): string {
  return "'" + value.replace(/'/g, "''") + "'";
}

function CommandCard({
  id,
  title,
  description,
  command,
  copied,
  disabled = false,
  onCopy,
}: {
  id: string;
  title: string;
  description: string;
  command: string;
  copied: string;
  disabled?: boolean;
  onCopy: (id: string, command: string) => void;
}) {
  return (
    <section className="migration-command">
      <div className="migration-command-heading">
        <div><b>{title}</b><p>{description}</p></div>
        <button type="button" className="secondary" disabled={disabled || !command} onClick={() => onCopy(id, command)}>
          {copied === id ? 'تم النسخ ✓' : 'نسخ الأمر'}
        </button>
      </div>
      <pre dir="ltr"><code>{command || 'أكمل البيانات المطلوبة بالأعلى لعرض الأمر.'}</code></pre>
    </section>
  );
}

export default function ServerMigrationPage() {
  const [mode, setMode] = useState<Mode>('data');
  const [status, setStatus] = useState<MigrationStatus | null>(null);
  const [statusLoading, setStatusLoading] = useState(true);
  const [statusError, setStatusError] = useState('');
  const [targets, setTargets] = useState<Target[]>([]);
  const [discovering, setDiscovering] = useState(false);
  const [discoverError, setDiscoverError] = useState('');
  const [selectedIp, setSelectedIp] = useState('');
  const [manualIp, setManualIp] = useState('');
  const [targetInstallerPath, setTargetInstallerPath] = useState('');
  const [targetInstallDirectory, setTargetInstallDirectory] = useState('C:\\Program Files\\Vet med');
  const [archivePath, setArchivePath] = useState('');
  const [joinPackagePath, setJoinPackagePath] = useState('C:\\Users\\Public\\Documents\\Vet med\\VetMed-Clinic-Join.zip');
  const [copied, setCopied] = useState('');
  const [copyError, setCopyError] = useState('');

  const targetIp = manualIp.trim() || selectedIp;
  const selectedTarget = useMemo(() => targets.find(item => item.ip_address === selectedIp) || null, [targets, selectedIp]);

  async function refreshStatus() {
    setStatusLoading(true);
    setStatusError('');
    try {
      setStatus(await api.serverMigrationStatus());
    } catch (error) {
      setStatusError((error as Error).message || 'تعذر قراءة حالة النقل.');
    } finally {
      setStatusLoading(false);
    }
  }

  async function discoverTargets() {
    setDiscovering(true);
    setDiscoverError('');
    setTargets([]);
    setSelectedIp('');
    setManualIp('');
    try {
      const result = await api.discoverServerMigrationTargets();
      setTargets(result.targets);
      if (result.targets.length === 1) {
        setSelectedIp(result.targets[0].ip_address);
        setManualIp(result.targets[0].ip_address);
      } else if (result.targets.length === 0) {
        setDiscoverError('لم يتم العثور على جهاز Vet med آخر يعلن عن نفسه على الشبكة الحالية. أدخل عنوان الجهاز يدويًا أو تأكد من تشغيل خادم الهدف.');
      } else {
        setDiscoverError('تم العثور على أكثر من جهاز. اختر الجهاز المقصود وتحقق من رمز شهادة العيادة قبل المتابعة.');
      }
    } catch (error) {
      setDiscoverError((error as Error).message || 'فشل البحث عن الأجهزة.');
    } finally {
      setDiscovering(false);
    }
  }

  async function copyCommand(id: string, command: string) {
    setCopyError('');
    try {
      await navigator.clipboard.writeText(command);
      setCopied(id);
      window.setTimeout(() => setCopied(current => current === id ? '' : current), 2200);
    } catch {
      setCopyError('تعذر النسخ التلقائي. حدّد الأمر الظاهر وانسخه يدويًا.');
    }
  }

  useEffect(() => { void refreshStatus(); }, []);

  const sourceSnapshotCommand = '& "$env:ProgramData\\VetMed\\scripts\\prepare-server-migration-source.ps1"';
  const targetInstallerCommand = targetInstallerPath.trim()
    ? '$installer = ' + psQuote(targetInstallerPath.trim()) + '; $previous = $env:VETMED_SKIP_SERVER_SETUP; $env:VETMED_SKIP_SERVER_SETUP = \'1\'; try { $process = Start-Process -FilePath $installer -Wait -PassThru; if ($process.ExitCode -ne 0) { throw \'Vet med installer failed or was cancelled.\' } } finally { if ($null -eq $previous) { Remove-Item Env:\\VETMED_SKIP_SERVER_SETUP -ErrorAction SilentlyContinue } else { $env:VETMED_SKIP_SERVER_SETUP = $previous } }'
    : '';
  const targetPrepareCommand = '& ' + psQuote(targetInstallDirectory.trim() + '\\resources\\server-package\\scripts\\install-server-migration-target.ps1') + ' -InstallDirectory ' + psQuote(targetInstallDirectory.trim());
  const sendCommand = archivePath.trim() && targetIp
    ? '& "$env:ProgramData\\VetMed\\scripts\\send-server-migration.ps1" -BackupFile ' + psQuote(archivePath.trim()) + ' -TargetIPv4 ' + psQuote(targetIp)
    : '';
  const restoreCommand = '& "$env:ProgramData\\VetMed\\scripts\\complete-server-migration.ps1"';
  const demoteCommand = joinPackagePath.trim()
    ? '& "$env:ProgramData\\VetMed\\scripts\\demote-old-server-to-client.ps1" -PackagePath ' + psQuote(joinPackagePath.trim())
    : '';
  const reconnectClientsCommand = '& "$env:ProgramData\\VetMed\\scripts\\discover-and-join-clinic.ps1"';

  return (
    <div className="server-migration-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">SERVER ROLE & CLINIC HANDOFF</p>
          <h1>نقل خادم العيادة</h1>
          <p className="muted">انقل استضافة العيادة إلى جهاز آخر أو ابدأ عيادة جديدة دون نقل السجلات.</p>
        </div>
        <button type="button" className="secondary" onClick={() => void refreshStatus()} disabled={statusLoading}>
          {statusLoading ? 'جارٍ التحديث…' : 'تحديث الحالة ↻'}
        </button>
      </div>

      <section className="panel migration-status-panel">
        <div className="panel-heading">
          <div><h2>حالة الخادم الحالي</h2><p className="muted">هذه الحالة تخص الخادم الذي يتصل به التطبيق الآن.</p></div>
          <span className={status?.production ? 'migration-pill ready' : 'migration-pill'}>{status?.production ? 'تشغيل إنتاجي' : 'بيئة تطوير'}</span>
        </div>
        {statusLoading ? <div className="timeline-loading"><span className="loading-spinner"/> جارٍ قراءة الحالة…</div>
          : statusError ? <div className="notice error" role="alert">{statusError}</div>
          : status && <div className="migration-status-grid">
            <div><span>قاعدة البيانات</span><b>{status.server_database}</b></div>
            <div><span>استقبال نقل جديد</span><b>{status.receiver_prepared ? 'مجهّز' : 'غير مجهّز'}</b></div>
            <div><span>استقبال قيد المعالجة</span><b>{status.receiver_processing ? 'نعم' : 'لا'}</b></div>
            <div><span>نسخة تنتظر الاستعادة</span><b>{status.pending_restore ? 'نعم' : 'لا'}</b></div>
          </div>}
        {status?.pending_restore && <div className="notice warning">توجد نسخة نقل مستلمة تنتظر الاستعادة Offline على هذا الجهاز. لا تبدأ عيادة جديدة ولا تنشئ مديرًا أولًا؛ أكمل إجراء الاستعادة من PowerShell كمسؤول.</div>}
        {status?.receiver_processing && <div className="notice warning">ملف رمز الاستقبال في حالة معالجة. لا تُعد تجهيز المستقبل ولا تنشئ رمزًا جديدًا قبل فحص حالة النسخة.</div>}
        {status && !status.production && <div className="notice warning">اكتشاف أجهزة LAN ونقل الخادم متاحان من نسخة الإنتاج المثبتة فقط، وليس من بيئة التطوير.</div>}
      </section>

      <section className="panel">
        <div className="panel-heading"><div><h2>نوع النقل</h2><p className="muted">اختر المسار قبل تشغيل أي أمر على الأجهزة.</p></div></div>
        <div className="migration-mode-grid">
          <button type="button" className={mode === 'data' ? 'migration-mode active' : 'migration-mode'} onClick={() => setMode('data')}>
            <span className="migration-mode-icon">▣</span><b>نقل العيادة بكل بياناتها</b><small>قاعدة البيانات والمرفقات وسجلات العيادة تنتقل إلى الخادم الجديد.</small>
          </button>
          <button type="button" className={mode === 'fresh' ? 'migration-mode active' : 'migration-mode'} onClick={() => setMode('fresh')}>
            <span className="migration-mode-icon">＋</span><b>خادم جديد فارغ</b><small>لا يتم نقل المرضى أو الحسابات أو السجلات. تبدأ عيادة مستقلة.</small>
          </button>
        </div>
        {mode === 'fresh' && <div className="notice warning migration-warning">هذا المسار لا ينقل أي بيانات. احتفظ بنسخة احتياطية مستقلة من الخادم القديم قبل المتابعة؛ لا يمكن دمج بياناته تلقائيًا في العيادة الجديدة لاحقًا.</div>}
      </section>

      {mode === 'data' ? <>
        <section className="panel">
          <div className="panel-heading"><div><h2>الجهاز المستهدف</h2><p className="muted">بعد تجهيز الجهاز الجديد كخادم احتياطي، ابحث عنه على الشبكة أو أدخل عنوان IPv4 الخاص به.</p></div><button type="button" className="secondary" onClick={() => void discoverTargets()} disabled={discovering || !status?.production}>{discovering ? 'جارٍ البحث…' : 'اكتشاف أجهزة الشبكة ↻'}</button></div>
          {targets.length > 0 && <label className="migration-field">الأجهزة المكتشفة
            <select value={selectedIp} onChange={event => {setSelectedIp(event.target.value);setManualIp(event.target.value);}}>
              <option value="">اختر جهازًا</option>
              {targets.map(item => <option key={item.ip_address} value={item.ip_address}>{item.ip_address} · {item.hostname}:{item.api_port}</option>)}
            </select>
          </label>}
          <label className="migration-field">عنوان IPv4 للجهاز المستهدف
            <input dir="ltr" value={manualIp} onChange={event => {setManualIp(event.target.value);setSelectedIp('');}} placeholder="192.168.1.50"/>
          </label>
          {selectedTarget && selectedIp === selectedTarget.ip_address && <div className="migration-fingerprint"><span>رمز التحقق الذي أعلنه الجهاز</span><b dir="ltr">{selectedTarget.verification_code}</b><small>SHA-256: <code>{selectedTarget.ca_sha256}</code></small></div>}
          {discoverError && <div className="notice warning" role="status">{discoverError}</div>}
          {copyError && <div className="notice warning" role="status">{copyError}</div>}
          <p className="migration-footnote">الاكتشاف يعرض الأجهزة التي ردّت على UDP/8766 فقط. لا يثبت أن الجهاز جاهز للاستقبال، ولا يُغني عن مطابقة رمز الشهادة الظاهر على شاشة الجهاز المستهدف.</p>
        </section>

        <section className="panel migration-steps-panel">
          <div className="panel-heading"><div><h2>خطوات نقل البيانات</h2><p className="muted">نفّذ الخطوات بالترتيب على الأجهزة الموضحة؛ لا تستأنف عمل العيادة قبل نجاح الاستعادة.</p></div><span className="migration-pill">7 خطوات</span></div>
          <div className="migration-step">
            <span className="migration-step-number">1</span>
            <div className="migration-step-content">
              <b>الجهاز الجديد — تثبيت البرنامج دون الانضمام للعيادة القديمة</b>
              <p>انقل ملف المثبّت إلى الجهاز الجديد ثم أدخل مساره. الأمر يضبط متغير التجاوز لهذه العملية فقط حتى لا ينضم المثبّت إلى الخادم القديم تلقائيًا؛ لا يوقف أو يغير الخادم القديم.</p>
              <label className="migration-field">مسار ملف مثبّت Vet med على الجهاز الجديد
                <input dir="ltr" value={targetInstallerPath} onChange={event => setTargetInstallerPath(event.target.value)} placeholder="C:\\Users\\Public\\Downloads\\Vet-med-setup.exe"/>
              </label>
              <CommandCard id="target-installer" title="تثبيت البرنامج على الجهاز الجديد" description="نفّذ على الجهاز الجديد — PowerShell بصلاحية Administrator." command={targetInstallerCommand} copied={copied} disabled={!targetInstallerCommand} onCopy={copyCommand}/>
            </div>
          </div>
          <div className="migration-step">
            <span className="migration-step-number">2</span>
            <div className="migration-step-content">
              <b>الجهاز الجديد — إنشاء خادم احتياطي فارغ وتجهيز الاستقبال</b>
              <p>بعد اكتمال التثبيت دون تشغيل إعداد الخادم، نفّذ هذا الأمر على الجهاز الجديد. ينشئ قاعدة PostgreSQL فارغة، يشغّل API، ويجهّز رمز استقبال أحادي الاستخدام. لا تنشئ حساب المدير الأول ولا تسجّل أي بيانات على هذا الجهاز.</p>
              <label className="migration-field">مجلد تثبيت Vet med على الجهاز الجديد
                <input dir="ltr" value={targetInstallDirectory} onChange={event => setTargetInstallDirectory(event.target.value)}/>
              </label>
              <CommandCard id="target-prepare" title="تجهيز الجهاز المستهدف" description="على الجهاز الجديد — PowerShell بصلاحية Administrator. يعرض رمز الاستقبال ورمز CA مرة واحدة." command={targetPrepareCommand} copied={copied} disabled={!targetPrepareCommand.trim()} onCopy={copyCommand}/>
              <div className="migration-inline-note">بعد نجاح هذه الخطوة، ارجع إلى هذه الصفحة واضغط «اكتشاف أجهزة الشبكة». لا تستخدم هذا الخادم كخادم عيادة فعلي قبل استعادة بيانات المصدر، ولا تُعد ضم أجهزة الموظفين أثناء وجود الخادمين على الشبكة.</div>
            </div>
          </div>
          <div className="migration-step">
            <span className="migration-step-number">3</span>
            <div className="migration-step-content">
              <b>الخادم القديم — تجميد الكتابة والنسخة النهائية</b>
              <p>بعد تجهيز الجهاز الجديد واكتشافه ومطابقة رمز CA، نفّذ الأمر على الجهاز القديم. سيوقف API ويأخذ نسخة نهائية مشفّرة ثم يعطّل مهمة الخادم. تتوقف أجهزة العيادة عن العمل حتى اكتمال الاستعادة.</p>
              <CommandCard id="source" title="تجهيز المصدر" description="على الجهاز القديم — PowerShell بصلاحية Administrator." command={sourceSnapshotCommand} copied={copied} onCopy={copyCommand}/>
            </div>
          </div>
          <div className="migration-step">
            <span className="migration-step-number">4</span>
            <div className="migration-step-content">
              <b>الجهاز القديم — إرسال الأرشيف المشفّر</b>
              <p>أدخل المسار الكامل للنسخة التي أنشأها أمر الخطوة 3 على الجهاز القديم، وتأكد من عنوان الجهاز الجديد. النقل يتحقق من شهادة الجهاز وبصمة SHA-256 قبل قبول الأرشيف.</p>
              <label className="migration-field">مسار ملف النسخة النهائية على الجهاز القديم
                <input dir="ltr" value={archivePath} onChange={event => setArchivePath(event.target.value)} placeholder="C:\ProgramData\VetMed\data\server-migration-outbox\VetMed_....vmbak"/>
              </label>
              <CommandCard id="send" title="إرسال النسخة" description="على الجهاز القديم — الأمر غير متاح حتى إدخال المسار وعنوان الهدف." command={sendCommand} copied={copied} disabled={!sendCommand} onCopy={copyCommand}/>
            </div>
          </div>
          <div className="migration-step">
            <span className="migration-step-number">5</span>
            <div className="migration-step-content">
              <b>الجهاز الجديد — استعادة البيانات والتحقق</b>
              <p>بعد ظهور رسالة VERIFIED على الجهاز القديم، نفّذ الأمر على الجهاز الجديد. سيستعيد قاعدة البيانات والمرفقات والخطة المرحلية، ويطبق Alembic، ثم يختبر جاهزية API قبل إعادة تشغيله.</p>
              <CommandCard id="restore" title="استعادة النسخة" description="على الجهاز الجديد — PowerShell بصلاحية Administrator." command={restoreCommand} copied={copied} onCopy={copyCommand}/>
              <div className="migration-inline-note">لا تفعّل الخادم القديم مجددًا بعد أن يبدأ الجهاز الجديد باستقبال تعديلات العيادة.</div>
            </div>
          </div>
          <div className="migration-step">
            <span className="migration-step-number">6</span>
            <div className="migration-step-content">
              <b>الجهاز القديم — التحويل إلى عميل</b>
              <p>انسخ ملف الانضمام الذي أنشأه الخادم الجديد إلى الجهاز القديم. أدخل مساره أدناه ثم نفّذ الأمر؛ ستظل خدمة الخادم القديمة معطلة وتبقى بياناتها محفوظة محليًا للاسترجاع.</p>
              <label className="migration-field">مسار حزمة الانضمام الجديدة على الجهاز القديم
                <input dir="ltr" value={joinPackagePath} onChange={event => setJoinPackagePath(event.target.value)} />
              </label>
              <CommandCard id="demote" title="ضم الجهاز القديم كعميل" description="على الجهاز القديم — PowerShell بصلاحية Administrator." command={demoteCommand} copied={copied} disabled={!demoteCommand} onCopy={copyCommand}/>
            </div>
          </div>
          <div className="migration-step">
            <span className="migration-step-number">7</span>
            <div className="migration-step-content">
              <b>كل أجهزة العيادة الأخرى — إعادة الاتصال بالخادم الجديد</b>
              <p>على كل جهاز موظف غير الخادم الجديد والجهاز القديم، شغّل أمر إعادة الاكتشاف من PowerShell بصلاحية Administrator. عنوان vetmed.local المحفوظ على الأجهزة الحالية قد يظل يشير إلى IP الخادم القديم، لذلك لن تتحول تلقائيًا. طابق رمز CA مع الرمز الظاهر على الخادم الجديد، ثم تحقق من جاهزية الاتصال على كل جهاز قبل استئناف العمل.</p>
              <CommandCard id="reconnect-clients" title="إعادة اكتشاف الخادم على هذا الجهاز" description="نفّذ على كل جهاز عميل موجود — PowerShell بصلاحية Administrator." command={reconnectClientsCommand} copied={copied} onCopy={copyCommand}/>
            </div>
          </div>
        </section>
      </> : <>
        <section className="panel migration-steps-panel">
          <div className="panel-heading"><div><h2>إنشاء خادم جديد دون نقل البيانات</h2><p className="muted">استخدم هذا المسار عندما تريد بدء قاعدة بيانات مستقلة تمامًا.</p></div><span className="migration-pill">4 خطوات</span></div>
          <div className="notice warning">سيظل تاريخ العيادة القديمة على جهازها القديم فقط. لا تستخدم هذا الاختيار إن كنت تحتاج ملفات المرضى أو الفواتير أو المخزون أو سجل التدقيق على الخادم الجديد.</div>
          <div className="migration-step"><span className="migration-step-number">1</span><div className="migration-step-content"><b>احفظ نسخة مستقلة من بيانات العيادة القديمة</b><p>استخدم صفحة النسخ الاحتياطي أو جهّز النسخة النهائية قبل إيقاف الخادم القديم.</p><CommandCard id="fresh-source" title="إيقاف الخادم القديم" description="على الجهاز القديم — PowerShell بصلاحية Administrator. ينشئ نسخة مشفرة أخيرة قبل التعطيل." command={sourceSnapshotCommand} copied={copied} onCopy={copyCommand}/></div></div>
          <div className="migration-step"><span className="migration-step-number">2</span><div className="migration-step-content"><b>ثبّت Vet med على الجهاز الجديد وأنشئ المدير الأول</b><p>بعد إيقاف الخادم القديم، شغّل المثبّت على الجهاز الجديد كخادم جديد، ثم أنشئ حساب المدير الأول. لا تشغّل أي أمر استقبال أو استعادة بيانات في هذا المسار.</p></div></div>
          <div className="migration-step"><span className="migration-step-number">3</span><div className="migration-step-content"><b>حوّل الجهاز القديم إلى عميل</b><p>انسخ حزمة الانضمام التي أنشأها الخادم الجديد إلى الجهاز القديم، ثم نفّذ أمر التحويل التالي.</p><label className="migration-field">مسار حزمة الانضمام الجديدة<input dir="ltr" value={joinPackagePath} onChange={event => setJoinPackagePath(event.target.value)}/></label><CommandCard id="fresh-demote" title="ضم الجهاز القديم" description="على الجهاز القديم — PowerShell بصلاحية Administrator." command={demoteCommand} copied={copied} disabled={!demoteCommand} onCopy={copyCommand}/></div></div>
          <div className="migration-step"><span className="migration-step-number">4</span><div className="migration-step-content"><b>أعد ربط كل أجهزة العيادة الأخرى</b><p>نفّذ أمر الاكتشاف التالي على كل جهاز عميل موجود بصلاحية Administrator. الأجهزة الحالية قد تحتفظ بعنوان الخادم القديم؛ طابق رمز CA مع الخادم الجديد وتأكد من جاهزية الاتصال على كل جهاز قبل استئناف العمل.</p><CommandCard id="fresh-reconnect-clients" title="إعادة اكتشاف الخادم الجديد" description="نفّذ على كل جهاز عميل موجود — PowerShell بصلاحية Administrator." command={reconnectClientsCommand} copied={copied} onCopy={copyCommand}/></div></div>
        </section>
      </>}

      <div className="migration-bottom-note">
        <b>حدود التنفيذ الحالية</b>
        <p>هذه الصفحة تختار المسار وتكتشف الأجهزة وتجهّز أوامر التشغيل وتتابع حالة خادم Vet med. تنفيذ أوامر التثبيت والإيقاف والاستعادة يتم من PowerShell بصلاحية Administrator على كل جهاز؛ التطبيق لا ينفّذ أوامر مرتفعة الصلاحية عن بُعد ولا يعرض نجاح خطوة لم يتم التحقق منها.</p>
      </div>
    </div>
  );
}

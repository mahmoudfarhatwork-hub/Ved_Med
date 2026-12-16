# Vet med — خريطة الوصول إلى إصدار Windows إنتاجي

**آخر مراجعة:** 16 ديسمبر 2026  
**النطاق:** Local V1 — Windows x64. Cloud/Hybrid/V2 لها بوابات مستقلة ولا تدخل في اعتماد Local V1.

## 1. قرار خط الإصدار الحالي

- مصدر الحقيقة: veterinarydev-png/Ved_Med فرع main.
- هذا المستودع mahmoudfarhatwork-hub/Ved_Med مرآة/مساحة اختبار ثانوية.
- رأس main هنا: 8c510d29026649b600f1e8b0235ffc21563dfb6d. لا توجد له تشغيلات Actions مسجلة في هذا المستودع، ولا يحتوي main على GitHub workflow.
- v0.4.20 هو آخر مثبت منشور موثق؛ 0.4.21 مرشح مصدر فقط.
- PR #4 المحلي مغلق وغير مدمج ومتفرع 215 commit ahead و3 behind؛ لا تدمجه كما هو.
- Primary PR #29 مفتوح Draft لدمج Local/Cloud/Hybrid، لكن لا يعتمد: Inbox staged، ولا يوجد conflict resolution أو attachment sync أو cutover/failover، واختبارات Windows على رأسه فشلت وSonar Quality Gate لم ينجح.
- راجع GITHUB_PR_AUDIT_AR.md للأدلة والروابط.

## 2. بوابات القبول

### Gate 0 — تثبيت مصدر الحقيقة
- SHA واحد معروف للمصدر والاختبار والمثبت والـManifest.
- سجل اختبار يوضح repo + branch + SHA + run ID + artifact hash.
- لا تخلط بين نجاح تشغيل على مرآة وبين نجاح commit لاحق في المصدر.
- مراجعة كل الملفات التي تغيرت بعد آخر اختبار؛ أي تغيير في المصدر يستلزم إعادة القبول المناسب.

### Gate 1 — جودة الكود والاعتماديات
- Backend pytest وcompile checks وفحوص النسخ/التبعيات.
- Frontend clean install/typecheck/production build.
- PowerShell parse لجميع ملفات scripts/modules.
- معالجة أخطاء Sonar / security / reliability وعدم تجاهل Quality Gate failures.

### Gate 2 — PostgreSQL 17
- migrations من قاعدة فارغة وترقية إصدار مدعوم.
- append-only ledgers وleast-privilege runtime role.
- finance/inventory concurrency وFEFO ومنع تكرار التحصيل أو الصرف.
- فحص عدم تغيير أو ترقية PostgreSQL موجود خارج نطاق Vet med.

### Gate 3 — Backup / Restore
- VMBK02 مشفر مع manifest/checksums.
- اختبار كلمة مرور صحيحة وخاطئة والملف التالف وانقطاع العملية.
- استعادة DB والمرفقات إلى Staging/مسار مستقل.
- مقارنة العلاقات والملفات وAudit chain وأرصدة المخزون والخزينة قبل/بعد.
- اختبار وسيط فعلي منفصل قبل اعتبار النسخ مقبولًا للعيادة.

### Gate 4 — Windows clean install / first-run
- Windows 10 و11 x64 نظيفان.
- تثبيت NSIS والتحقق من PostgreSQL 17 service isolation.
- تشغيل first-run وإعداد CA/TLS وACL وFirewall على Private profile.
- إنشاء المدير الأول على بيانات اختبار، والتحقق من Health/Ready.
- تشغيل Employee-PC join والتحقق من CA وHTTPS وتسجيل الدخول.
- إعادة تشغيل الخدمة ثم إعادة تشغيل نظام Windows كاملًا والتحقق من recovery.

### Gate 5 — Real clinic LAN
- خادم Windows واحد وجهازا Windows عميلان فعليان على LAN حقيقية.
- نفس قاعدة البيانات عبر API؛ لا مشاركة SQLite ولا فتح PostgreSQL على LAN.
- اختبارات concurrent write، disconnect/reconnect، IP change، client restart وserver reboot.
- لا تعتبر Docker أو عدة عمليات API على loopback اختبار LAN فعليًا.

### Gate 6 — Clinic workflows
- مالك/حيوان/زيارة/تشخيص/وصفة/تطعيم/مرفق.
- فاتورة، مدفوعات جزئية، مرتجعات، دفتر نقدية، مخزون وFEFO.
- دور استقبال وطبيب ومدير وحدود صلاحيات.
- طباعة A4 والإيصالات باللغة العربية.
- Backup ثم restore ومراجعة النتائج من التطبيق.

### Gate 7 — Release security
- لا أسرار أو مفاتيح خاصة داخل Desktop أو Git أو EXE.
- TLS/ACL/firewall/CORS وواجهات الإدارة مراجعة.
- NSIS مبني من SHA المختبر نفسه.
- SHA-256 manifest مطابق بعد التنزيل.
- Authenticode signing وPublisher/SmartScreen acceptance.
- Upgrade/uninstall مع إثبات بقاء ProgramData والنسخ والبيانات.

### Gate 8 — Clinic sign-off
- قبول الطبيب لمسارات الملف الطبي.
- قبول الاستقبال للفواتير والطباعة.
- قبول المدير للصلاحيات والمخزون والنسخ والاستعادة.
- توقيع مالك العيادة على سيناريوهات الاختبار والنسخة ونتائج restore.
- لا بيانات مرضى حقيقية قبل اكتمال ذلك.

## 3. أدلة التشغيل الحالية وما لا تثبته

- PR #4 run #47429360590: اختبارات backend/frontend/PostgreSQL وencrypted backup-restore وNSIS build وinstaller smoke نجحت؛ لكن cleanup فشل وfirst-run ورفع artifact تم تخطيهما، لذلك workflow فشل إجمالًا.
- PR #4 run #47429350999: Windows installer smoke فشل.
- PR #4 LAN sandbox #47429360692: نجاح محاكاة Docker فقط.
- Primary PR #29 runs #47611730052 و#47611727006 فشلت على Windows، بينما #47611730079 نجح كمحاكاة LAN.
- Primary PR #29 Sonar Quality Gate أظهر Reliability C وSecurity E.
- Run #49002792852 بنتيجة 7/7 و223 Backend tests في Test2 mirror هو دليل لمرآة وSHA محددين، وليس قبولًا آليًا لكل source commit لاحق أو لاختبار العيادة الميداني.

## 4. Cloud / R2 / Hybrid / V2

- لا يدخل Cloud ضمن Local V1 release gate إلا إذا أعلنت النسخة رسميًا أنها تدعمه.
- أي إعلان Cloud يتطلب Cloud API حيًا على HTTPS، migrations، login/permissions، Private Storage E2E، وDB+attachments archive/restore.
- R2 يحتاج bucket ومفاتيح من المالك، migration يتحقق من تنزيل نسخة R2 وSHA-256 ثم restore drill.
- Hybrid يتطلب Inbox apply، conflict resolution، attachment sync، bidirectional sync، single-writer cutover وrollback وsplit-brain prevention.
- V2 Android remote manager لا يعتبر منفذًا حتى وجود تطبيق Android قابل للبناء والتوقيع والاختبار واتصال Cloud آمن.

## 5. سياسة الإصدار

لا Tag إنتاجي ولا نشر تجاري قبل Gate 0–8 على مرشح SHA واحد مطابق. استخدام Dummy data فقط حتى القبول. لا ترقية قواعد إنتاج أو تهيئة خدمات مدفوعة دون موافقة المالك الصريحة.
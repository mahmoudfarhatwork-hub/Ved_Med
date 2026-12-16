# Vet med — Build & Acceptance Status

**آخر تحديث:** 16 ديسمبر 2026  
**المستودع:** mahmoudfarhatwork-hub/Ved_Med (نسخة ثانوية للاختبار/المزامنة)  
**main:** 8c510d29026649b600f1e8b0235ffc21563dfb6d  
**Source version:** 0.4.21 candidate  
**Latest published Windows installer:** 0.4.20 في المستودع الأساسي  
**Production decision:** NOT APPROVED — dummy-data testing only.

## 1. Git state

- PRs #1–#8 كلها مغلقة. PR #9 هو الوحيد المفتوح حاليًا، وهو Draft توثيقي لتحديث الحالة؛ لا توجد PR برمجية مفتوحة.
- PR #2 مدمج في main. PR #5 مدمج داخل فرع PR #4 فقط. بقية PRs المغلقة غير مدمجة.
- فرع PR #4 work/sync-control-ui-2026-12-01 ما زال موجودًا، لكنه ليس PR نشطًا.
- ملف تفاصيل الفروع والـPRs وقرار الدمج: [docs/GITHUB_PR_AUDIT_AR.md](docs/GITHUB_PR_AUDIT_AR.md).

## 2. Exact-head CI evidence

### Current main SHA

لم تظهر تشغيلات Actions مرتبطة برأس 8c510d2... عند البحث عن حدث Pull Request، ولا يوجد مجلد .github/workflows في main. لذلك لا توجد نتيجة CI حالية تثبت هذا الرأس مباشرة. عبارة “7/7 validated” في رسالة commit لا تكفي وحدها كدليل.

### Closed PR #4 SHA

الرأس 1a4b9e579bfc01752b875e5c786be2ceb61a9f5b له ثلاثة تشغيلات موثقة:
- #47429360590 Windows PR: failed إجمالًا؛ معظم Linux/PostgreSQL checks نجحت، كما نجحت NSIS build وFlaUI build وinstaller install/launch/uninstall. لكن cleanup لـPostgreSQL فشل، فfirst-run ورفع artifact تم تخطيهما.
- #47429350999 Windows push: failed؛ installer smoke failed.
- #47429360692 LAN sandbox: success في محاكاة Docker فقط.

لا يوجد Installer asset مطابق لهذا الرأس، ولا يجوز ربط أصول Draft من commits أقدم به.

## 3. Release state

- 0.4.20 هو آخر Windows installer منشور موثق في المستودع الأساسي.
- 0.4.21 مرشح مصدر وليس إصدارًا منشورًا.
- ملفات Draft Releases في هذا المستودع تجريبية وتخص رؤوسًا سابقة؛ لا يوجد أصل إصدار مطابق لرأس main الحالي.
- خط الأنابيب الحالي لا يثبت توقيع Authenticode أو Publisher identity.

## 4. Local V1 readiness

الكود الأساسي لـLocal V1 موجود، لكن القبول النهائي لم يكتمل. لا يوجد دليل قبول موثق على رأس main الحالي لكل مما يلي:
- clean Windows first-run server provisioning.
- reboot كامل لنظام Windows ثم تعافي الخدمة والـAPI.
- Server + جهازا Windows فعليان على LAN حقيقية.
- restore drill من وسيط منفصل إلى Staging ومقارنة كل العلاقات والمرفقات والـAudit والأرصدة.
- قبول مالك العيادة وتوقيع الطبيب/الاستقبال/المدير.

اختبارات PostgreSQL وBackup/Restore التي نجحت في CI هي اختبارات آلية على رؤوس محددة، وليست بديلًا عن الاختبار الفعلي للعيادة.

## 5. Cloud / Hybrid / V2

- Cloud/Supabase/R2: كود تأسيسي جزئي على فروع PR قديمة وPrimary PR #29؛ لا توجد خدمة API منشورة ومقبولة E2E على Supabase/R2.
- Hybrid: حالة Inbox الموثقة staged_not_applied؛ لا يوجد apply engine أو conflict resolution أو attachment sync أو cutover/rollback بلا split-brain معتمد.
- V2: Android remote-manager مخطط، لكنه غير منفذ كتطبيق في شجرة المصدر الحالية. لا تُعلن نسبة إجمالية دون نطاق ومتطلبات قبول ثابتة.

## 6. Cross-repository context

في المستودع الأساسي veterinarydev-png/Ved_Med:
- PR #29 مفتوح Draft، ونتائج Windows على رأسه فشلت (#47611730052 و#47611727006)، بينما LAN simulation #47611730079 نجح. Sonar Quality Gate فشل (Reliability C, Security E).
- PR #39 مفتوح لتوثيق مصدر ونتائج Local V1؛ لا يغلق بوابات reboot/LAN/restore/clinic acceptance.
- Run #49002792852 بنتيجة 7/7 و223 Backend tests في Test2 mirror هو دليل لمرآة وSHA محددين، وليس قبولًا آليًا لكل source commit لاحق أو لاختبار العيادة الميداني.

## 7. Next actions (without production mutation)

1. ثبّت مصدرًا أساسيًا واحدًا ونسخة candidate SHA محددة.
2. عالج فشل Windows/Sonar على PR #29 أو أعد تقسيم Cloud وHybrid إلى PRs أصغر.
3. انقل من PR #4 الوظائف غير الموجودة فقط بعد مقارنة الملفات والـmigrations مع Primary main؛ لا تدمج الفرع كاملًا.
4. نفّذ first-run/reboot/client join على Windows نظيف، ثم قبول LAN حقيقي وrestore خارجي.
5. لا تصدر Tag/Installer تجاريًا قبل توقيع القبول والموافقة.

**قاعدة:** لا تستخدم real patient data، ولا تعتبر Docker simulation أو وجود الكود أو Draft EXE قبول إنتاج.
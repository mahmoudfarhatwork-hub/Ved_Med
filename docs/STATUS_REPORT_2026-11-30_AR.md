# تقرير حالة Vet med — 30 نوفمبر 2026

## النتيجة التنفيذية

**المستودع المستخدم:** `mahmoudfarhatwork-hub/Ved_Med` (الحساب الاحتياطي).  
**فرع الاختبار:** `work/cloud-readiness-2026-11-30`  
**PR:** [#2](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/2) — مفتوح وDraft.  
**Commit المختبر:** `862cebb639374069482406b944efaef11613d7cb`.

<summary>
آخر تشغيل CI رقم [46422834554](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/46422834554) نجح على الاحتياطي وعلى commit رأس PR #2 نفسه: **6/6 jobs ناجحة**. تم بناء Windows NSIS installer بنجاح واجتاز smoke test للتثبيت والتشغيل والإزالة. الناتج Draft Release للاختبار وليس إصدارًا عامًا.
</summary>

## 1. تفاصيل CI والبناء

| البوابة | النتيجة |
|---|---|
| Desktop frontend typecheck + production build | ناجحة |
| Backend test suite + SQLite migration smoke test | ناجحة |
| PostgreSQL 17 migrations + immutable ledger checks | ناجحة |
| PostgreSQL 17 concurrency (FEFO / finance) | ناجحة |
| PostgreSQL 17 encrypted backup + attachments restore | ناجحة |
| Windows NSIS build + install/launch/uninstall smoke test | ناجحة |

- Draft Release: [Vet med PR #2 test build](https://github.com/mahmoudfarhatwork-hub/Ved_Med/releases/tag/untagged-8f077a70f779bebcb451).
- Installer: `Vet.med_0.4.21_x64-setup.exe` — 2,057,147 bytes.
- يوجد manifest للـ SHA-256 مع المثبّت.
- **تنبيه:** الـ EXE هو Desktop client فقط. لا يثبت FastAPI أو PostgreSQL ولا ينشئ خادم العيادة.
- النسخة 0.4.21 ليست Production Release بعد، وPR #2 لم يُدمج.

## 2. ما هو موجود حاليًا

- سجلات طبية وملفات المالكين والحيوانات والزيارات والتشخيص والوصفات والتطعيمات والفحوصات والإجراءات والتخدير والتنويم والمتابعات والمرفقات.
- مستخدمون وصلاحيات API، وتسجيل دخول username/password، وحماية المدير الرئيسي وتغيير كلمة المرور المؤقتة عند أول دخول ضمن PR #2.
- سجل تدقيق، وتغذية نشاط موظفين لحظية للمدير في الأساس البرمجي.
- فواتير ومدفوعات جزئية وخصومات واستردادات ومصروفات ودفتر نقدية وتسويات موردين.
- مخزون ودفعات وصلاحية وFEFO وتحويل وحدات العبوة إلى وحدة أساسية، وعمليات مرتجعات وتسويات.
- نسخة سطح مكتب عربية RTL.
- نسخ احتياطي محلي مشفر لقاعدة البيانات والمرفقات، مع إنشاء/قائمة/تحقق في الواجهة، واستعادة Offline كإجراء صيانة.

**نقطة ناقصة في النظام الأساسي:** ربط اعتماد الفاتورة بحركة مخزون ذرية ومنع تكرار الترحيل/السحب الزائد ما زال بندًا مستقلًا.

## 3. Supabase / Cloud

تم التحقق مباشرة من المشروع الحالي:

- الحالة `ACTIVE_HEALTHY`، PostgreSQL 17.12، المنطقة `eu-central-1`.
- 37 جدول public، وجميعها عليها RLS.
- 37 سياسة حماية موجودة.
- ثلاث migrations مطبقة.
- ثلاث Storage buckets خاصة، وليست public:
  - `medical-attachments` — 25 MiB.
  - `profile-photos` — 5 MiB.
  - `user-profile-photos` — 5 MiB.
- Security Advisor: لا توجد lints أمنية حاليًا.
- قاعدة البيانات بلا بيانات عيادة؛ عدد المستخدمين صفر، ولم يُنشأ المدير الأول.
- Performance Advisor يعرض 88 ملاحظة INFO عن unused indexes؛ تراجع بعد ظهور workload حقيقي، ولا تُحذف حاليًا.

**ما لم يكتمل:** لا توجد خدمة FastAPI منشورة ومتّصلة بـ Supabase من طرف إلى طرف. قائمة خدمات Render الحالية فارغة. كود Storage adapter وCloud bootstrap موجود ومختبر في CI، لكن لم يجر اختبار رفع/تنزيل فعلي من Desktop عبر خدمة Cloud منشورة.

## 4. Local

- يوجد Script لتجهيز PostgreSQL 17 محليًا عبر Docker Compose أو استخدام PostgreSQL موجود.
- يثبت API كـ Windows Task Scheduler وينتظر جاهزية قاعدة البيانات.
- صياغة PowerShell اجتازت فحص Windows CI.
- لم يجر بعد اختبار تثبيت السيرفر فعليًا على جهاز Windows داخل العيادة، ولا اختبار عميلين على LAN مع TLS/Firewall/ACLs.

لذلك لا تعتبر نسخة العميل وحدها نظامًا محليًا مكتمل التشغيل؛ يجب إعداد خادم API وقاعدة البيانات أولًا.

## 5. Hybrid / المزامنة / Failover

| الخاصية | الحالة |
|---|---|
| Local↔Cloud live sync | غير منفذة |
| Outbox / cursors / retry / idempotency | غير منفذة |
| Conflict queue ومراجعة المدير | غير منفذة |
| Tombstones ومزامنة الحذف | غير منفذة |
| مزامنة المرفقات مع الاستئناف والتحقق | غير منفذة |
| Cloud DB + Storage backup/restore | غير منفذة، ومقفولة عمدًا |
| Automatic failover / rollback | غير منفذ |

يجب إكمال Cloud backup/restore قبل المزامنة الثنائية، ثم تنفيذ cutover مضبوط وحل تعارضات؛ لا يجوز الاعتماد على last-write-wins في الحسابات والمخزون والملفات الطبية.

## 6. نسب الإنجاز

هذه نسب تقديرية حسب نطاق طلب النسخة، وليست قياسًا آليًا:

| المسار | التقدير |
|---|---:|
| وظائف البرنامج الأساسية الطبية والإدارية | 85% |
| المستخدمون والصلاحيات والتدقيق | 90% |
| Desktop + Windows installer | 95% |
| إعداد Local server وLAN | 70% |
| أساس Supabase/Cloud (DB + RLS + Storage + adapter) | 65% |
| تشغيل Cloud end-to-end عبر API منشور | 10% |
| النسخ والاستعادة المحلية | 85% |
| Cloud backup/restore | 0% |
| Hybrid + sync + conflict handling | 0% |
| Automatic failover | 0% |
| اختبار عيادة فعلية وقبول إنتاج | 10% |

**النتيجة المجمعة:**
- **نسخة Local التجريبية ببيانات وهمية:** نحو **75%** من التنفيذ المطلوب؛ الباقي الأهم هو تشغيل واختبار خادم Local على Windows فعليًا واختبار الشبكة.
- **النسخة الكاملة التي تشمل Local + Cloud + Hybrid + Sync + Failover:** نحو **55%**.
- **CI وبناء المثبّت على رأس PR الحالي:** **6/6 بوابات ناجحة**. هذا لا يعني أن المنتج كله 100% أو أنه معتمد للإنتاج.

## 7. خطة التنفيذ التالية

1. **Supabase/Cloud:** إعداد خدمة API وربطها بـ Supabase، اختبار Bootstrap/Login والصلاحيات ورفع/تنزيل الملفات، ثم بناء Cloud backup/restore كامل. لا تنشأ خدمات Render أو تكاليف قبل موافقة صريحة على الخطة والتكلفة.
2. **Local:** تجربة Script على Windows 10/11، اختبار Docker وPostgreSQL موجود، Task Scheduler، ثم LAN بجهازين وTLS/Firewall.
3. **Hybrid والإضافات:** stable IDs + outbox + cursors + retries + conflict queue + attachment sync، وبعدها cutover/failover/rollback.
4. **الأعمال السابقة:** Invoice-to-inventory posting، ثم الدمج الآمن للسجلات وبقية الإضافات.
5. **القبول النهائي:** اختبار ميداني ببيانات وهمية، واستعادة مستقلة، ومراجعة الصلاحيات والطباعة والتوقيع.

## 8. حدود ما تم تغييره

تم تحديث هذا التقرير والخطة على **فرع العمل في المستودع الاحتياطي فقط**. لم يتم دمج PR #2، أو تعديل main، أو نشر Render، أو إنشاء مدير/بيانات عيادة على Supabase، أو نشر Production Release.

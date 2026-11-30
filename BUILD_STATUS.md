# Vet med — Build & Acceptance Status

**آخر تحديث:** 30 نوفمبر 2026 — 15:12 بتوقيت القاهرة  
**المستودع المعتمد للعمل:** `mahmoudfarhatwork-hub/Ved_Med` (الاحتياطي)  
**فرع العمل:** `work/cloud-readiness-2026-11-30`  
**النسخة المرشحة:** `0.4.21`  
**آخر commit تم اختباره:** `862cebb639374069482406b944efaef11613d7cb`

## الحالة الحالية المؤكدة

- PR #2 بعنوان Local / Cloud readiness مفتوح كـ Draft ولم يُدمج بعد. يحتوي 11 commit و37 ملفًا متغيرًا.
- تشغيل GitHub Actions رقم [46422834554](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/46422834554) تم على المستودع الاحتياطي وعلى رأس PR #2 نفسه (`862cebb639374069482406b944efaef11613d7cb`) وانتهى بـ **success: 6 من 6 jobs**.
- اجتازت البوابات: Frontend typecheck/build، مجموعة اختبارات Backend وترحيل SQLite، ترحيلات PostgreSQL 17 وحماية السجلات، تزامن FEFO والتسويات والمدفوعات، اختبار النسخ المشفر والاستعادة لقاعدة البيانات والمرفقات، وبناء NSIS على Windows مع فحص تثبيت/تشغيل/إزالة.
- تم إنشاء Draft Release لاختبار PR #2: [pr-2-862cebb63937](https://github.com/mahmoudfarhatwork-hub/Ved_Med/releases/tag/untagged-8f077a70f779bebcb451). يحتوي `Vet.med_0.4.21_x64-setup.exe` بحجم 2,057,147 بايت وملف manifest للـ SHA-256.
- هذا **اختبار إصدار على فرع PR** وليس إصدارًا عامًا أو Production Release. آخر إصدار عام سابق ما زال v0.4.20.
- لم يتم دمج PR #2 إلى main، ولم يتم نشر خدمة على Render.

## التحقق من Supabase

المشروع `Ved_Med` نشط وصحته `ACTIVE_HEALTHY`، ويعمل PostgreSQL 17.12 في منطقة `eu-central-1`.

- 37 جدولًا في public، وRLS مفعّل على 37/37.
- 37 سياسة حماية موجودة؛ وفحص Security Advisor الحالي لم يعرض مخالفات أمنية.
- ثلاث migrations مسجلة: cloud baseline، security/FK index hardening، وStorage upload limits.
- ثلاث حاويات Storage خاصة:
  - `medical-attachments`: حد 25 MiB وملفات PDF/JPEG/PNG/WebP/TXT/CSV.
  - `profile-photos`: حد 5 MiB وصور JPEG/PNG/WebP.
  - `user-profile-photos`: حد 5 MiB وصور JPEG/PNG/WebP.
- قاعدة البيانات بلا سجلات عيادة حتى الآن، وجدول المستخدمين يحتوي صفر مستخدمين. لم يتم إنشاء المدير الأول.
- Performance Advisor يعرض 88 ملاحظة INFO عن فهارس غير مستخدمة؛ لا تُحذف هذه الفهارس الآن، لأن المشروع لم يبدأ عليه حمل تشغيل فعلي بعد.

## حالة الأنظمة

- **وظائف النظام الأساسية:** السجلات الطبية، المستخدمون والصلاحيات، المالية، المخزون، الوحدات والتحويلات، FEFO، سجل التدقيق ونشاط الموظفين موجودة في قاعدة الكود. دمج الفاتورة مع حركة المخزون تلقائيًا ما زال بندًا منفصلًا.
- **Windows Desktop:** نسخة العميل تُبنى بنجاح، واختبار NSIS على CI نجح. المثبّت الحالي هو عميل سطح المكتب فقط؛ لا يثبت PostgreSQL أو FastAPI Server.
- **Local:** يوجد `scripts/install-local-server.ps1` لتجهيز PostgreSQL 17 وFastAPI كـ Windows Task Scheduler. فحص صياغة PowerShell نجح على Windows CI، لكن لم يتم بعد اختبار إعداد السيرفر على جهاز عيادة فعلي أو اختبار LAN بين جهازين مع TLS والجدار الناري.
- **Cloud foundation:** Supabase schema/security/storage جاهز مبدئيًا، ويوجد Storage adapter وCloud bootstrap محمي وفحص schema adoption في الكود. لا يوجد حتى الآن FastAPI service منشور ومتصل بـ Supabase من طرف إلى طرف.
- **Render:** قائمة الخدمات الحالية فارغة؛ لا توجد خدمة API أو قاعدة بيانات Render منشأة.
- **Local backup/restore:** النسخ المشفر لقاعدة PostgreSQL والمرفقات اجتاز اختبار CI. الاستعادة التشغيلية على وسيط منفصل وجهاز معزول داخل العيادة لا تزال مطلوبة.
- **Cloud backup/restore:** غير منفذ؛ مسارات النسخ السحابية تفشل بأمان حتى يتم دعم قاعدة البيانات وملفات Supabase Storage معًا.
- **Hybrid / Local↔Cloud sync:** غير منفذ. لا توجد حاليًا outbox/events أو sync cursors أو tombstones أو conflict workflow أو idempotent replay.
- **Automatic failover:** غير منفذ ولا يصح وصف التخزين السحابي وحده بأنه تحويل تلقائي إلى Cloud.

## معايير الاستخدام

النسخة الحالية مرشح جيد لاختبار تقني مضبوط ببيانات وهمية بعد تجهيز API محليًا. لا تستخدم سجلات أو بيانات مرضى أو بيانات مالية حقيقية قبل اختبار أجهزة العيادة والشبكة والاستعادة ومراجعة الصلاحيات. نجاح CI يثبت نجاح الوظائف التي شغّلها الـ workflow، ولا يثبت وحده قبول العيادة أو جاهزية الإنتاج.

## ترتيب التنفيذ المعتمد

1. إكمال Cloud/Supabase من قاعدة البيانات والتخزين إلى API متصل واختبار رفع/تنزيل حقيقي، ثم Cloud backup/restore. نشر Render أو إنشاء موارد مدفوعة يظل متوقفًا لحين موافقة صريحة على الخطة والتكلفة.
2. إكمال وتجربة Local server setup على Windows 10/11، ثم اختبار عميلين على LAN مع TLS وFirewall وصلاحيات الملفات.
3. بناء Hybrid والمزامنة وحل التعارضات والتحويل بين Local وCloud، بعد إثبات الاستعادة السحابية.
4. استكمال الأعمال السابقة: ربط ترحيل الفاتورة بالمخزون، دمج سجلات المالك/الحيوان بمراجعة، ثم بقية إضافات التشغيل والعيادة.
5. إتمام قبول العيادة الفعلي قبل إنتاج نهائي.

**قرار الإصدار:** أبقِ PR #2 مفتوحًا وDraft إلى أن تكتمل مراجعة الكود والتجربة العملية. لا تنشر v0.4.21 كإصدار Production ولا تدمج PR تلقائيًا.

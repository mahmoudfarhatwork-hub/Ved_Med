# مراجعة فروع وPull Requests — Vet_Med

**تاريخ المراجعة:** 16 ديسمبر 2026  
**النطاق:** mahmoudfarhatwork-hub/Ved_Med فقط، مع قسم منفصل لمستودع المصدر الأساسي.  
**الفرع الافتراضي:** main — 8c510d29026649b600f1e8b0235ffc21563dfb6d.

## النتيجة السريعة

PRs #1 إلى #8 مغلقة. بعد هذه المراجعة فُتح PR #9 كـDraft توثيقي فقط لتحديث ملفات الحالة؛ لا توجد PR برمجية مفتوحة في هذا المستودع. إغلاق PR لا يعني دمجه. PR #2 فقط مدمج في main ضمن PRs #1–#8، بينما PR #5 مدمج داخل فرع PR #4 وليس داخل main.

## PRs في هذا المستودع

| PR | الحالة | المحتوى | القرار |
|---|---|---|---|
| [#1](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/1) | Closed / Draft / غير مدمج | سياسة المدير الأساسي وتغيير كلمة المرور أول مرة | متجاوز؛ نفس الهدف جُمّع في #2 المدمج. لا تعِده. |
| [#2](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/2) | Closed / Merged | جمع Local/Cloud bootstrap وإصلاح migrations وسياسة المدير الأساسي | موجود في main. لا يحتاج دمجًا جديدًا. |
| [#3](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/3) | Closed / Draft / غير مدمج | Cloud backup إلى Supabase مؤقتًا، VMBK02 archive chunks، تحضير ترحيل R2 | محتواه أصبح ضمن سلسلة PR #4؛ لا تحيِه منفردًا. الخدمات الحية وR2 لم تُقبل. |
| [#4](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/4) | Closed / Draft / غير مدمج | Sync manager UI، Peers، Inbox staging، Outbox/Ack، نقل/Cloud backup foundations، Windows hardening، Docker LAN sandbox، مستندات القبول | لا تدمجه كما هو. مفيد كمصدر انتقائي فقط؛ يحتاج port/rebase على مصدر اليوم ومراجعة كاملة واختبارات جديدة. |
| [#5](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/5) | Closed / Merged إلى فرع #4 | إصلاح multi-peer acknowledgements وtombstones وإعادة إرسال التاريخ للـpeer الجديد/المعاد تفعيله | مدمج في فرع #4، وليس في main. لا تدمجه مرة ثانية. خذ التغييرات فقط عند نقل ميزة Sync. |
| [#6](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/6) | Closed / Draft / غير مدمج | ملف متطلبات رئيسي وروابط توثيق | متجاوز؛ نقلت الوثيقة إلى فرع #4. هذه النسخة الحالية تعيد إنشاء المرجع على خط main المحدث. |
| [#7](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/7) | Closed / غير مدمج | إصلاح PSModulePath في اختبار Windows PowerShell 5.1 الخاص بـfirst-run | لا تدمجه تلقائيًا؛ افحص هل المشكلة ما زالت موجودة في الاختبار الحالي، ثم انقل إصلاحًا محدودًا فقط إذا أعاد الاختبار إثباتها. |
| [#8](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/8) | Closed / Draft / غير مدمج | Mirror مؤقت لمصدر Primary بغرض CI | لا يُدمج. فشل Actions كان بسبب runner_id=0 قبل تنفيذ الخطوات؛ لم ينتج دليل اختبار للكود. |

## هل PR #4 مكرر لما في main؟

ليس بالكامل، وليس مطلوبًا دمجه كما هو.

- main الحالي يحتوي تطبيق Local V1 الأساسي: Desktop/Server، إعداد PostgreSQL 17 المحلي، إعداد خدمة API، وضم أجهزة الموظفين.
- main لا يحتوي apps/desktop/src/SyncPage.tsx ولا وحدات apps/server/app/sync.py وcloud_backup.py وbackup_storage.py التي تظهر على فرع #4.
- لذلك شاشة إدارة الأقران وInbox وطبقة Sync/Cloud backup ليست موجودة بصورة مكافئة في main.
- مع ذلك، مقارنة main...work/sync-control-ui-2026-12-01 تظهر أن الفرع متشعب: **215 commit ahead و3 commits behind**. قاعدة المقارنة هي commit 7572bf56... وليس رأس main الحالي.
- مقارنة فرع PR #3 بفرع PR #4 تظهر أن #4 متقدم عليه 119 commit ولا يتأخر عنه؛ أي أن #4 يحتوي خط #3 مع أعمال إضافية.

**القرار الهندسي:** لا تدمج PR #4، ولا تعتبره غير ضروري بالكامل. اعتبره مصدرًا لتصميم/تنفيذ ميزات لم تصل إلى main، ثم انقل المطلوب على فرع جديد مبني على أحدث Primary main، مع فصل Local fixes عن Cloud وHybrid. يجب مقارنة migrations وmodels وAPI وUI والـtests يدويًا/آليًا وإعادة تشغيل القبول على الرأس الجديد. لا تستخدم merge مباشر لفرع عمره 215 commit.

## أدلة Actions على PR #4

رأس الفرع: 1a4b9e579bfc01752b875e5c786be2ceb61a9f5b.

- [Windows PR run #47429360590](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/47429360590): فشل كتشغيل كامل. Backend وFrontend وPostgreSQL migrations وconcurrency وencrypted backup/restore نجحت؛ NSIS build وFlaUI build وInstall/Launch/Uninstall smoke نجحت؛ لكن تنظيف PostgreSQL 17 على Runner فشل، لذلك first-run ورفع Release asset تم تخطيهما.
- [Windows push run #47429350999](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/47429350999): فشل؛ NSIS build نجح لكن Install/Launch/Uninstall smoke فشل.
- [LAN sandbox #47429360692](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/47429360692): نجح في محاكاة Docker لثلاث عقد API وعميلين افتراضيين؛ ليس أجهزة Windows فعلية ولا LAN عيادة.
- لا يوجد Release asset مربوط بالرأس الحالي #4؛ ملفات Draft Release المنشورة في هذا المستودع تخص commits أقدم.

## المستودع الأساسي — أرقام PR مختلفة

هذه PRs في veterinarydev-png/Ved_Med وليست PRs في المستودع الحالي:

- [Primary PR #29](https://github.com/veterinarydev-png/Ved_Med/pull/29): مفتوح Draft، الرأس e89acdd2002c99ffbda91d9647e7ee0d36913b20، 223 commit و104 ملفات. يجمع Local V1 + Cloud Supabase/R2 + Hybrid transport/UI. غير جاهز للدمج: Inbox ما زال staged، ولا apply engine أو conflict resolution أو attachment sync أو automatic cutover/failover؛ الخدمات الحية غير مختبرة. تشغيل Windows PR #47611730052 وpush #47611727006 فشلا، وLAN simulation #47611730079 نجح. Sonar Quality Gate أبلغ Reliability C وSecurity E على PR.
- [Primary PR #39](https://github.com/veterinarydev-png/Ved_Med/pull/39): مفتوح، غير Draft، تعديل توثيقي واحد لتسجيل أدلة Local V1. قابل للدمج تقنيًا حسب GitHub وقت الفحص، لكن لا توجد مراجعات مسجلة. لا يثبت reboot كامل أو LAN عيادة أو restore من وسيط خارجي؛ وهذه تظل بوابات مفتوحة.

## قرار الدمج النهائي

- PR #9 هو الوحيد المفتوح هنا، وهو توثيقي فقط؛ اتركه Draft للمراجعة. لا توجد PR برمجية مفتوحة تحتاج دمجًا.
- لا تفتح PR جديدًا لنسخ فرع #4 كاملًا.
- لا تدمج PR #29 الأساسي حتى تُحل بوابات Cloud/Hybrid وWindows exact-head وSonar Quality Gate.
- PR #39 الأساسي توثيقي فقط؛ يمكن مراجعته منفصلًا، ولا يغلق بوابات الإنتاج.

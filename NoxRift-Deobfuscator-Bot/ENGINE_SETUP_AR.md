# محركات فك التشويش المتخصصة في NoxRift

تُثبّت هذه الإصدارات المثبتة (pinned) من أربعة مشاريع مفتوحة المصدر، مع توثيق تراخيص كل محرك أدناه:

- **unprom**: يعالج Prometheus Lua ونسخاً متوافقة، بما فيها Vmify عندما يطابق البنية المدعومة.
- **luraph-deobfuscator-updated**: يعالج بصمات محددة من Luraph وWeAreDevs/Prometheus. الإصدار Alpha ويدعم عائلات محدودة فقط؛ يحتاج Java 8+ لمسار Luraph، بينما مسار WeAreDevs لا يحتاج Java.
- **wad-deobf**: يعالج بنية WeAreDevs WAD v1.0.0 المعروفة.
- **MoonVeil Profile Toolkit**: مسار تجريبي لبنية MoonVeil 2.0.26 المحددة فقط. يتطلب Node.js 18+ وPython 3.10+. يستخدم محللاً ثابتاً ولا يشغّل Lua المرفوع. الحالة `recovered_unverified` تعني أن المصدر اجتاز فحوص الاستعادة/النحو، ولا تعني إثبات تكافؤ وقت التشغيل.

التثبيت:

```powershell
python -m pip install -r requirements.txt
```

تحقق من وجود Node.js 18+ وJava 8+ لمسار Luraph، ثم أعد تشغيل البوت.

يستدعي NoxRift الأدوات عبر subprocess بدون shell، مع مهلة زمنية وحدود للناتج. لا يشغّل السكربت المرفوع مباشرة ولا يستدعي Roblox APIs. شغّل البوت بحساب/حاوية نظام محدودة الصلاحيات؛ حدود subprocess ليست بديلاً عن عزل نظام التشغيل.

## الاكتشاف

يتم اختيار المحرك فقط عند وجود مؤشرات واضحة. MoonVeil v1.4.5 وv2.1.0 غير موجهين إلى محرك 2.0.26. إذا لم يتعرف النظام على العينة، يستخدم التحويلات النصية الآمنة الموجودة ولا يدّعي نجاح فك VM. إذا كان المحرك غير مثبت، تظهر رسالة إعداد بدلاً من نتيجة وهمية.

## التراخيص والمصادر

- luraph-deobfuscator-updated — MIT: https://github.com/tonybolivar/luraph-deobfuscator-updated (v0.2.0)
- unprom — MIT: https://github.com/yennylol/unprom
- wad-deobf — MIT: https://github.com/AnnonyA/WAD-deobf
- MoonVeil Profile Toolkit — MIT (الأدوات الأصلية فقط؛ parser المضمّن له إشعار منفصل): https://github.com/Nonition/MoonveilDeobfuscator

احتفظ بإشعارات تراخيص المشاريع الأصلية عند توزيع الحزم. هذه المحركات ليست universal ولا تضمن استعادة أسماء المتغيرات أو التعليقات أو تنسيق المصدر الأصلي.

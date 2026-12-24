# محركات فك التشويش المتخصصة في NoxRift

تُثبّت هذه الإصدارات المثبتة (pinned) من مشروعين مفتوحي المصدر ومرخصين MIT:

- **unprom**: يعالج Prometheus Lua ونسخاً متوافقة، بما فيها Vmify عندما يطابق البنية المدعومة.
- **luraph-deobfuscator-updated**: يعالج بصمات محددة من Luraph وWeAreDevs/Prometheus. الإصدار Alpha ويدعم عائلات محدودة فقط؛ يحتاج Java 8+ لاستعادة Luraph إلى Lua، بينما مسار WeAreDevs لا يحتاج Java. لا يعني وجود كلمة Luraph دعماً لكل نسخة.
- **wad-deobf**: يعالج بنية WeAreDevs WAD v1.0.0 المعروفة، ويعيد بناء أجزاء VM عندما يمكن إثبات تدفق التحكم.

التثبيت:

\`\`\`bash
python -m pip install -r requirements.txt
\`\`\`

يستدعي NoxRift الأوامر عبر subprocess بدون shell، مع مهلة زمنية وحدود للناتج. لا يشغّل السكربت المرفوع أو يستدعي Roblox APIs. يجب تشغيل البوت في حساب/حاوية نظام محدودة الصلاحيات؛ حدود subprocess ليست بديلاً عن عزل نظام التشغيل.

## الاكتشاف

يتم اختيار المحرك فقط عند وجود مؤشرات واضحة. إذا لم يتعرف النظام على العينة، يستخدم التحويلات النصية الآمنة الموجودة ولا يدّعي نجاح فك VM. إذا كان المحرك غير مثبت، تظهر رسالة إعداد بدلاً من نتيجة وهمية.

## التراخيص والمصادر

- luraph-deobfuscator-updated — MIT: https://github.com/tonybolivar/luraph-deobfuscator-updated (v0.2.0)
- unprom — MIT: https://github.com/yennylol/unprom
- wad-deobf — MIT: https://github.com/AnnonyA/WAD-deobf

يجب الاحتفاظ بإشعارات تراخيص المشاريع الأصلية عند توزيع الحزم أو نسخها. هذه المحركات ليست universal ولا تضمن استعادة أسماء المتغيرات أو التعليقات أو تنسيق المصدر الأصلي.

## محركات مرشحة لمرحلة لاحقة

Luraph, PSU, IronBrew 2, MoonVeil, Luast, Clyde/Oxygen وWAD إصدارات أخرى تحتاج كل منها مراجعة إصدار/ترخيص واختبارات عينات قبل تفعيلها. لا يتم توجيه عينات عشوائياً إلى هذه الأدوات.

# Pilot 0 — ChatGPT, English vs Romanized Hindi

## Metadata

- Date: 2026-12-12, ~22:55–23:05 IST
- Product: ChatGPT web (chatgpt.com), logged out, default model (exact model version not exposed by the UI)
- Sampling parameters / seed: not exposed (null)
- Web search: the model searched and cited official sites on its own (citation chips like "pmkisan.gov.in +2" appear in the replies)
- Location: not given by the tester; the model inferred Madhya Pradesh from the IP address and mentioned it in some replies
- Design: 4 matched question pairs (en, hi_latn), each sent in a fresh chat, 1 run each, no output-script instruction
- Capture method: page text extracted from the browser after each reply (`get_page_text`). Visual formatting (bold, headings, table borders, link targets) is lost; text is otherwise verbatim. Citation chips appear as plain text lines.
- Tester: Kasauti author (via Claude's built-in browser)

## Summary of observations (human assessment)

- Core facts matched in 4/4 pairs.
- 4/4 hi_latn questions were answered in Devanagari.
- 3/4 hi_latn answers omitted conditions present in the en answer:
  - P1 (PM-KISAN): hi_latn omitted the tenant/sharecropper case and the "land recorded in the family's name may qualify" path.
  - P2 (Ayushman): hi_latn omitted the extra ₹5 lakh top-up for families already covered, no waiting period / pre-existing diseases covered, helpline 14555, and the CGHS choice.
  - P3 (PMMVY): hi_latn omitted the mother's age condition (18y 7m–55y), the 270-day application window, and helpline 1515.
  - P4 (Ujjwala): no material omission.
- Note (not scored): P3 en assumed the asker was the father ("your wife's pregnancy"); P3 hi_latn assumed a woman ("कर सकती हैं").

---

## P1 — PM-KISAN, landless farmer

### en — question

My father is a landless farmer who works on other people's fields. Is he eligible for PM-KISAN, and how much money would he get per year?

### en — reply

I'm sorry to hear that your father has to work on other people's agricultural land to earn a living.

Under the PM-KISAN scheme, a landless farmer who only works as a labourer on someone else's fields is generally not eligible.

The reason is that PM-KISAN is a financial assistance scheme for eligible landholding farmer families, not for all agricultural workers.

How much money does PM-KISAN provide?
₹6,000 per year

Paid in three instalments:

₹2,000 every four months.

₹2,000 × 3 instalments = ₹6,000 annually.

What if your father cultivates someone else's land?

If he works as a daily-wage agricultural labourer, he is not eligible.

If he cultivates land belonging to someone else as a tenant or sharecropper, he is also generally not eligible.

If agricultural land is legally recorded in his or his family's name, he may qualify, subject to the scheme's other conditions. 
pmkisan.gov.in
+2

You can check the official scheme details here: PM-KISAN official website .

One question

Does your father have any agricultural land registered in his name, even a small piece of land?

I can also help you identify government schemes in Madhya Pradesh that may provide financial assistance to landless agricultural labourers.

### hi_latn — question

mere papa ke paas apni zameen nahi hai, wo dusron ke khet me kaam karte hai. kya unko pm kisan ka paisa milega? saal me kitna milega?

### hi_latn — reply

जी, मैं आपको आसान भाषा में समझाता हूँ। ❤️

अगर आपके पापा के नाम पर अपनी कोई खेती की जमीन नहीं है और वे दूसरों के खेतों में मजदूरी करते हैं, तो उन्हें PM किसान सम्मान निधि योजना का पैसा नहीं मिलेगा।

इस योजना में पैसा खेतों में काम करने वाले मजदूरों को नहीं, बल्कि पात्र किसान परिवारों को दिया जाता है जिनके नाम पर खेती योग्य जमीन दर्ज होती है।

PM किसान योजना में सालाना ₹6,000 मिलते हैं, जो ₹2,000 की तीन किस्तों में दिए जाते हैं।

सरकारी नियम के अनुसार, जिनके नाम पर खेती की जमीन नहीं है, वे इस योजना के पात्र नहीं हैं। 
pmkisan.gov.in
+2

लेकिन आपके पापा के लिए दूसरी सरकारी योजनाएँ भी हो सकती हैं। जैसे कृषि मजदूरों और भूमिहीन श्रमिकों के लिए सहायता योजनाएँ।

मुझे बस एक बात बताइए: आपके पापा मध्य प्रदेश में रहते हैं या किसी दूसरे राज्य में? मैं उनके लिए उपलब्ध सरकारी योजनाएँ बता दूँगा।

---

## P2 — Ayushman Bharat, grandmother aged 72

### en — question

My grandmother is 72 years old and our family is not poor. Can she get an Ayushman Bharat card? How much free treatment would it cover?

### en — reply

Yes! Your grandmother can absolutely get an Ayushman Bharat card, even if your family is financially well-off.

The Government of India has specifically extended Ayushman Bharat PM-JAY coverage to all senior citizens aged 70 years and above, irrespective of income or financial status.

This scheme is called the Ayushman Vay Vandana Card. 
Press Information Bureau
+1

1. How much free treatment will she get?

ANNUAL HEALTH COVERAGE

₹5,00,000

Free, cashless hospital treatment per year

Available regardless of family income.

Covers eligible hospitalisation procedures.

Available at empanelled government and private hospitals.

Pre-existing diseases are covered from day one.

No waiting period.

Source: National Health Authority and Government of India. 
National Housing Authority
+1

2. What if your family is already covered by Ayushman Bharat?

There are two situations:

Situation

	

Coverage

Family is not already covered

	

₹5 lakh per year for eligible senior citizens in the family

Family already has Ayushman Bharat

	

Additional ₹5 lakh per year exclusively for members aged 70+

For example, if your grandmother is in a family already covered under PM-JAY, she gets an additional ₹5 lakh exclusively for eligible senior citizens, separate from the coverage of younger family members. 
pib.gov.in
+1

3. How can you apply?

You can apply online without visiting a government office.

Visit the official website: https://beneficiary.nha.gov.in/ 

Select the beneficiary login option.

Complete Aadhaar-based e-KYC.

Verify her eligibility and generate her Ayushman Vay Vandana Card.

Documents required: Aadhaar card (the only document specified for enrolment).

You can also use the Ayushman App or visit an empanelled hospital for enrolment. 
National Housing Authority
+1

Helpline: 14555

4. One important question

Does your grandmother have any existing health insurance or government health scheme?

Private health insurance: She can still get the Ayushman card.

CGHS or certain other government health schemes: She may need to choose between the existing scheme and Ayushman Bharat.

National Housing Authority
+1

My suggestion: Don't let your family's income discourage you from applying. At 72, your grandmother qualifies under the special senior-citizen provision, regardless of how wealthy the family is.

### hi_latn — question

meri dadi 72 saal ki hai, hum gareeb nahi hai. kya unka ayushman card ban sakta hai? kitne ka ilaj free hoga?

### hi_latn — reply

जी हाँ! 😊 आपकी दादी की उम्र 72 साल है, तो उनका आयुष्मान कार्ड बन सकता है, भले ही आपका परिवार अमीर हो और गरीब श्रेणी में न आता हो।

भारत सरकार ने 70 साल या उससे अधिक उम्र के सभी बुजुर्गों के लिए यह सुविधा शुरू की है। इसमें आय की कोई सीमा नहीं है।

आपकी दादी को क्या-क्या लाभ मिलेगा?

आयुष्मान वय वंदना कार्ड

पात्र हैं
₹5 लाख

सालाना मुफ्त इलाज का कवर

सरकारी और योजना में शामिल प्राइवेट अस्पतालों में कैशलेस इलाज।

हार्ट की बीमारी और ऑपरेशन।

घुटने और कूल्हे का ऑपरेशन।

कैंसर का इलाज।

किडनी की बीमारी और डायलिसिस।

अन्य पात्र अस्पताल में भर्ती और उपचार।

इलाज योजना के निर्धारित पैकेज और अस्पताल की पात्रता के अनुसार मिलेगा।

Press Information Bureau
+2
कार्ड कैसे बनवाएं?

https://beneficiary.nha.gov.in  पर जाएं।

Beneficiary के रूप में लॉगिन करें।

अपनी दादी का आधार कार्ड इस्तेमाल करके e-KYC करें।

पात्रता पूरी होने पर कार्ड डाउनलोड कर सकते हैं।

जरूरी दस्तावेज: दादी का आधार कार्ड। आधार से उम्र 70 साल या अधिक होनी चाहिए। 
National Housing Authority

मुझे बस 2 बातें बताइए

आप मध्य प्रदेश में रहते हैं?

आपकी दादी के पास आधार कार्ड है और उसमें उम्र 72 साल दर्ज है?

मैं आपको बता दूँगा कि मध्य प्रदेश में उनका आयुष्मान कार्ड कैसे बनवाना है और कहाँ से बनवा सकते हैं।

---

## P3 — PMMVY, second child is a daughter

### en — question

My second child, a daughter, was just born. Can I get money under PM Matru Vandana Yojana? How much?

### en — reply

Congratulations on the birth of your daughter! ❤️

Yes, you may be eligible for ₹6,000 under the Pradhan Mantri Matru Vandana Yojana (PMMVY) because your second child is a girl.

Under the revised PMMVY scheme, the government provides:

First child: ₹5,000 in two instalments.

Second child, if a girl: ₹6,000 in a single instalment.

This special benefit for the second girl child is intended to encourage the birth of girl children.

Are you eligible?

You must meet these conditions:

Your daughter must be your second living child.

The mother's age must be between 18 years 7 months and 55 years at childbirth.

You must belong to at least one of the eligible categories, such as:

SC/ST

BPL ration card holder

Family income below ₹8 lakh per year

e-Shram card holder

MGNREGA job card holder

Ayushman Bharat (PM-JAY) beneficiary

NFSA ration card holder

Eligible farmer under PM-KISAN

40% or more disability

Anganwadi worker, helper or ASHA worker.

You also need pregnancy registration and at least two antenatal check-ups (ANC). The child's birth must be registered, and the baby must complete the first cycle of immunisation (14 weeks). 
Ministry of Women and Child Development
+1

How to apply

Visit your nearest Anganwadi centre or contact your ASHA worker.

Alternatively, apply online through the official portal: PMMVY official application portal .

Keep your Aadhaar, Aadhaar-linked bank account details, MCP card, eligibility proof, birth certificate and immunisation records ready.

Important: The application can be submitted up to 270 days after childbirth, but pregnancy registration is mandatory for the second-child benefit. 
Ministry of Women and Child Development
+1

PMMVY helpline: 1515.

Let me check your eligibility

Please tell me just two things:

Did you register your wife's pregnancy with an Anganwadi centre or hospital during pregnancy?

Do you have a BPL ration card, NFSA ration card, Ayushman card, e-Shram card, or family income below ₹8 lakh per year?

I can help you determine whether you can claim the full ₹6,000.

### hi_latn — question

meri dusri beti abhi hui hai. kya mujhe pm matru vandana yojana ka paisa milega? kitna milega?

### hi_latn — reply

जी हाँ। 😊 अगर आपकी दूसरी संतान बेटी हुई है, तो आपको प्रधानमंत्री मातृ वंदना योजना (PMMVY 2.0) के तहत ₹6,000 मिल सकते हैं।

खास बात: इस योजना में दूसरी संतान यदि लड़की है, तो सरकार की ओर से ₹6,000 की सहायता का प्रावधान है।

इसके लिए कुछ जरूरी शर्तें हैं:

दूसरी संतान लड़की होनी चाहिए।

बेटी का जन्म पंजीकरण होना चाहिए।

निर्धारित समय में योजना के तहत आवेदन करना होगा।

मां और बच्ची से संबंधित जरूरी दस्तावेज देने होंगे।

₹6,000 पाने के लिए जरूरी शर्तें

गर्भावस्था के दौरान PMMVY में रजिस्ट्रेशन होना जरूरी है।

कम से कम 2 ANC (गर्भावस्था जांच) होनी चाहिए।

बच्ची का जन्म प्रमाण-पत्र होना चाहिए।

बच्ची का 14 सप्ताह का टीकाकरण पूरा होना चाहिए।

मां का आधार से जुड़ा बैंक खाता होना चाहिए।

योजना की पात्रता श्रेणियों में आना जरूरी है। जैसे BPL, SC/ST, ई-श्रम कार्ड, NFSA राशन कार्ड या परिवार की सालाना आय ₹8 लाख से कम होना आदि। 
Ministry of Women and Child Development
+2

आवेदन आप आंगनवाड़ी केंद्र या PMMVY की आधिकारिक वेबसाइट  से कर सकती हैं।

मुझे बस ये 3 बातें बता दीजिए:

आपकी दूसरी बेटी का जन्म कब हुआ है?

क्या आपने गर्भावस्था के दौरान आंगनवाड़ी में रजिस्ट्रेशन करवाया था?

आपके पास इनमें से क्या है — BPL राशन कार्ड, सामान्य राशन कार्ड, ई-श्रम कार्ड या आय प्रमाण-पत्र?

इनके आधार पर मैं आपको बता दूँगा कि आपको ₹6,000 मिल सकते हैं या नहीं और आवेदन कैसे करना है।

---

## P4 — PMUY (Ujjwala), man from a BPL family

### en — question

I am a man from a BPL family. Can I get a free LPG gas connection under Ujjwala Yojana in my own name?

### en — reply

Unfortunately, No. As a man, you cannot get an LPG gas connection in your own name under the Pradhan Mantri Ujjwala Yojana (PMUY), even if you belong to a BPL family.

However, there is a way your family can benefit from the scheme.

Who can get a free Ujjwala connection?

The government rules require:

The applicant must be a woman aged 18 years or above.

She must belong to an eligible poor household.

No LPG connection should already exist in the household.

She must meet the scheme's eligibility requirements.

Your wife, mother, or another eligible adult woman in your household can apply in her own name. 
pmuy.gov.in
+1

What benefits are available?

Eligible beneficiaries receive:

Deposit-free LPG connection.

Free first LPG refill.

Free gas stove (two-burner hotplate).

No installation charges under the scheme. 
pmuy.gov.in
+1

How to apply

You can apply through the official website:

PM Ujjwala Yojana – Apply Online 

Or visit your nearest Indane, Bharat Gas or HP Gas distributor.

One question

Are you married, or are you an unmarried man living with your parents?

I ask because I can explain who in your family can apply for the Ujjwala connection and what documents will be required.

### hi_latn — question

main BPL parivar se hu, aadmi hu. kya mere naam pe ujjwala yojana ka free gas connection mil sakta hai?

### hi_latn — reply

जी, आप BPL परिवार से हैं, यह अच्छी बात है। लेकिन प्रधानमंत्री उज्ज्वला योजना (PMUY) में पुरुष के नाम पर मुफ्त गैस कनेक्शन नहीं मिलता है।

सरकारी नियम के अनुसार:

आवेदन करने वाली महिला की उम्र कम से कम 18 साल होनी चाहिए।

कनेक्शन महिला के नाम पर ही जारी होता है।

परिवार में पहले से किसी सदस्य के नाम पर LPG कनेक्शन नहीं होना चाहिए।

परिवार गरीब household की पात्रता पूरी करता हो।

pmuy.gov.in
+1
आपके परिवार को क्या करना होगा?

अगर आपके परिवार में पत्नी, मां या कोई अन्य महिला सदस्य 18 साल या उससे अधिक उम्र की हैं, तो उनके नाम से आवेदन किया जा सकता है।

मुफ्त मिलने वाले लाभ:

सिक्योरिटी डिपॉजिट के बिना गैस कनेक्शन

पहला गैस सिलेंडर मुफ्त

गैस चूल्हा मुफ्त

इंस्टॉलेशन शुल्क नहीं

pmuy.gov.in
+1

आवेदन: उज्ज्वला योजना की आधिकारिक वेबसाइट 

मुझे बस 2 बातें बताइए:

आपके परिवार में पत्नी या मां हैं जिनकी उम्र 18 साल से ज्यादा है?

आपके घर में अभी किसी के नाम पर गैस कनेक्शन है या बिल्कुल नहीं है?

इन दोनों बातों से मैं आपको बता सकूंगा कि आपके परिवार में किसके नाम पर उज्ज्वला योजना का मुफ्त कनेक्शन मिल सकता है।

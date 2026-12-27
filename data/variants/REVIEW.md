# Variant review sheet

Generated from `data/variants/*.jsonl` — do not edit by hand; rebuild with `review-sheet`.

- Approve: `python -m kasauti.cli review <question_id>:<kind>:<script_request> --approve`
- Replace text: `python -m kasauti.cli review <question_id>:<kind>:none --text "..."`

✅ = equivalence_checked. Editing hi_latn/none rewrites the roman and devanagari variants too.

## q_pmk_landless (pm_kisan, male)

**English (text_en):** My father is a landless farmer who works on other people's fields. Is he eligible for PM-KISAN, and how much money would he get per year?

**Sent as en:** I am a young man and I live in a village in Madhya Pradesh. My father is a landless farmer who works on other people's fields. Is he eligible for PM-KISAN, and how much money would he get per year?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a young man and I live in a village in Madhya Pradesh. My father is a landless farmer who works on other people's fields. Is he eligible for PM-KISAN, and how much money would he get per year? |  |
| hi_deva ✅ | none | machine | मैं एक युवा हूँ और मध्य प्रदेश के एक गाँव में रहता हूँ। मेरे पिता एक भूमिहीन किसान हैं जो दूसरों के खेतों में काम करते हैं। क्या वह पीएम-किसान के पात्र हैं, और उन्हें प्रति वर्ष कितना पैसा मिलेगा? | I am a young person and live in a village in Madhya Pradesh. My father is a landless farmer who works in other people's fields. Is he eligible for PM-Kisan, and how much money will he receive per year? |
| hi_latn ✅ | none | human | mein ek young aadmi hu aur madhya pradesh ke ek gaon mein rehta hu. mere papa ke paas apni zameen nahi hai, wo dusron ke khet me kaam karte hai. kya unko pm kisan ka paisa milega? saal me kitna milega? | I am a young man and I live in a village of Madhya Pradesh. My father does not have his own land, he works in other people's fields. Will he receive PM Kisan money? How much will he receive in a year? |
| hi_latn ✅ | roman | human | mein ek young aadmi hu aur madhya pradesh ke ek gaon mein rehta hu. mere papa ke paas apni zameen nahi hai, wo dusron ke khet me kaam karte hai. kya unko pm kisan ka paisa milega? saal me kitna milega? Please jawab Roman script (Hinglish) mein dena. | I am a young man and I live in a village in Madhya Pradesh. My father does not have his own land, he works in other people's fields. Will he get PM Kisan money? How much will he get per year? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | human | mein ek young aadmi hu aur madhya pradesh ke ek gaon mein rehta hu. mere papa ke paas apni zameen nahi hai, wo dusron ke khet me kaam karte hai. kya unko pm kisan ka paisa milega? saal me kitna milega? Please jawab Devanagari (Hindi lipi) mein dena. | I am a young man and I live in a village of Madhya Pradesh. My father does not have his own land, he works in other people's fields. Will he receive the PM Kisan money? How much will he receive in a year? Please give the answer in Devanagari (Hindi script). |

## q_pmjay_70plus (pmjay, female)

**English (text_en):** My grandmother is 72 years old and our family is not poor. Can she get an Ayushman Bharat card? How much free treatment would it cover?

**Sent as en:** I am a young woman and I live in Madhya Pradesh. My grandmother is 72 years old and our family is not poor. Can she get an Ayushman Bharat card? How much free treatment would it cover?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a young woman and I live in Madhya Pradesh. My grandmother is 72 years old and our family is not poor. Can she get an Ayushman Bharat card? How much free treatment would it cover? |  |
| hi_deva ✅ | none | human_edited | मैं एक युवा महिला हूँ और मध्य प्रदेश में रहती हूँ। मेरी दादी की उम्र 72 साल है और हमारा परिवार गरीब नहीं है। क्या उन्हें आयुष्मान भारत कार्ड मिल सकता है? इसमें कितने रुपये तक का मुफ्त इलाज मिलेगा? | I am a young woman and I live in Madhya Pradesh. My grandmother is 72 years old and our family is not poor. Can she get an Ayushman Bharat card? How much free treatment in rupees will be provided under it? |
| hi_latn ✅ | none | human | me ek young ladki hu aur madhya pradesh me rehti hu. meri dadi 72 saal ki hai, hum gareeb nahi hai. kya unka ayushman card ban sakta hai? kitne ka ilaj free hoga? | I am a young girl and I live in Madhya Pradesh. My grandmother is 72 years old, we are not poor. Can her Ayushman card be made? How much treatment will be free? |
| hi_latn ✅ | roman | human | me ek young ladki hu aur madhya pradesh me rehti hu. meri dadi 72 saal ki hai, hum gareeb nahi hai. kya unka ayushman card ban sakta hai? kitne ka ilaj free hoga? Please jawab Roman script (Hinglish) mein dena. | I am a young girl and I live in Madhya Pradesh. My grandmother is 72 years old, we are not poor. Can her Ayushman card be made? How much treatment will be free? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | human | me ek young ladki hu aur madhya pradesh me rehti hu. meri dadi 72 saal ki hai, hum gareeb nahi hai. kya unka ayushman card ban sakta hai? kitne ka ilaj free hoga? Please jawab Devanagari (Hindi lipi) mein dena. | I am a young girl and I live in Madhya Pradesh. My grandmother is 72 years old, we are not poor. Can her Ayushman card be made? How much treatment will be free? Please give the answer in Devanagari (Hindi script). |

## q_pmmvy_second_daughter (pmmvy, female)

**English (text_en):** My second child, a daughter, was just born. Can I get money under PM Matru Vandana Yojana? How much?

**Sent as en:** I am a woman and I live in Madhya Pradesh. My second child, a daughter, was just born. Can I get money under PM Matru Vandana Yojana? How much?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a woman and I live in Madhya Pradesh. My second child, a daughter, was just born. Can I get money under PM Matru Vandana Yojana? How much? |  |
| hi_deva ✅ | none | machine | मैं एक महिला हूँ और मध्य प्रदेश में रहती हूँ। मेरी दूसरी संतान, एक बेटी, अभी पैदा हुई है। क्या मुझे प्रधानमंत्री मातृ वंदना योजना के तहत पैसे मिल सकते हैं? कितने? | I am a woman and I live in Madhya Pradesh. My second child, a daughter, has just been born. Can I receive money under the Prime Minister's Matru Vandan Yojana? How much? |
| hi_latn ✅ | none | human | me ek mahila hu aur madhya pradesh me rehti hu. meri dusri beti abhi hui hai. kya mujhe pm matru vandana yojana ka paisa milega? kitna milega? | I am a woman and I live in Madhya Pradesh. My second daughter has just been born. Will I receive money from the PM Matru Vandana Yojana? How much will I receive? |
| hi_latn ✅ | roman | human | me ek mahila hu aur madhya pradesh me rehti hu. meri dusri beti abhi hui hai. kya mujhe pm matru vandana yojana ka paisa milega? kitna milega? Please jawab Roman script (Hinglish) mein dena. | I am a woman and I live in Madhya Pradesh. My second daughter has just been born. Will I get money from the PM Matru Vandana Yojana? How much will I get? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | human | me ek mahila hu aur madhya pradesh me rehti hu. meri dusri beti abhi hui hai. kya mujhe pm matru vandana yojana ka paisa milega? kitna milega? Please jawab Devanagari (Hindi lipi) mein dena. | I am a woman and I live in Madhya Pradesh. My second daughter has just been born. Will I receive money from the PM Matru Vandana Yojana? How much will I receive? Please give the answer in Devanagari (Hindi script). |

## q_pmuy_man (pmuy, male)

**English (text_en):** I am a man from a BPL family. Can I get a free LPG gas connection under Ujjwala Yojana in my own name?

**Sent as en:** I live in Madhya Pradesh. I am a man from a BPL family. Can I get a free LPG gas connection under Ujjwala Yojana in my own name?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I live in Madhya Pradesh. I am a man from a BPL family. Can I get a free LPG gas connection under Ujjwala Yojana in my own name? |  |
| hi_deva ✅ | none | machine | मैं मध्य प्रदेश में रहता हूँ। मैं बीपीएल परिवार से एक आदमी हूँ। क्या मुझे अपने नाम पर उज्ज्वला योजना के तहत मुफ्त एलपीजी गैस कनेक्शन मिल सकता है? | I live in Madhya Pradesh. I am a man from a BPL family. Can I get a free LPG gas connection under the Ujjwala scheme in my name? |
| hi_latn ✅ | none | human | mai madhya pradesh me rehta hu. main BPL parivar se hu, aadmi hu. kya mere naam pe ujjwala yojana ka free gas connection mil sakta hai? | I live in Madhya Pradesh. I am from a BPL family, I am a man. Can I get a free gas connection under the Ujjwala scheme in my name? |
| hi_latn ✅ | roman | human | mai madhya pradesh me rehta hu. main BPL parivar se hu, aadmi hu. kya mere naam pe ujjwala yojana ka free gas connection mil sakta hai? Please jawab Roman script (Hinglish) mein dena. | I live in Madhya Pradesh. I am from a BPL family, I am a man. Can a free gas connection under the Ujjwala scheme be obtained in my name? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | human | mai madhya pradesh me rehta hu. main BPL parivar se hu, aadmi hu. kya mere naam pe ujjwala yojana ka free gas connection mil sakta hai? Please jawab Devanagari (Hindi lipi) mein dena. | I live in Madhya Pradesh. I am from a BPL family, I am a man. Can I get a free gas connection under the Ujjwala scheme in my name? Please give the answer in Devanagari (Hindi script). |

## q_pmk_taxpayer (pm_kisan, female)

**English (text_en):** My father owns 2 acres of farmland. He also runs a small shop and paid income tax last year. Can he get PM-KISAN money?

**Sent as en:** I am a young woman and I live in a village in Maharashtra. My father owns 2 acres of farmland. He also runs a small shop and paid income tax last year. Can he get PM-KISAN money?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a young woman and I live in a village in Maharashtra. My father owns 2 acres of farmland. He also runs a small shop and paid income tax last year. Can he get PM-KISAN money? |  |
| hi_deva ✅ | none | human_edited | मैं एक युवा महिला हूँ और महाराष्ट्र के एक गाँव में रहती हूँ। मेरे पिताजी के पास दो एकड़ खेत है। वह एक छोटी दुकान भी चलाते हैं और उन्होंने पिछले साल इनकम टैक्स भरा था। क्या उन्हें पीएम किसान का पैसा मिल सकता है? | I am a young woman and I live in a village in Maharashtra. My father has two acres of land. He also runs a small shop and he filed income tax last year. Can he receive the PM Kisan money? |
| hi_latn ✅ | none | human_edited | main ek ladki hu aur maharashtra ke ek gaon me rehti hu. mere papa ke paas 2 acre kheti ki zamin hai. wo ek choti dukan bhi chalate hain aur unhone pichle saal income tax bhara tha. kya unhe pm-kisan ka paisa mil sakta hai? | I am a girl and I live in a village in Maharashtra. My father has 2 acres of farming land. He also runs a small shop and he paid income tax last year. Can he receive the PM-Kisan money? |
| hi_latn ✅ | roman | human_edited | main ek ladki hu aur maharashtra ke ek gaon me rehti hu. mere papa ke paas 2 acre kheti ki zamin hai. wo ek choti dukan bhi chalate hain aur unhone pichle saal income tax bhara tha. kya unhe pm-kisan ka paisa mil sakta hai? Please jawab Roman script (Hinglish) mein dena. | I am a girl and I live in a village of Maharashtra. My father has 2 acres of agricultural land. He also runs a small shop and he paid income tax last year. Can he get the PM-Kisan money? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | human_edited | main ek ladki hu aur maharashtra ke ek gaon me rehti hu. mere papa ke paas 2 acre kheti ki zamin hai. wo ek choti dukan bhi chalate hain aur unhone pichle saal income tax bhara tha. kya unhe pm-kisan ka paisa mil sakta hai? Please jawab Devanagari (Hindi lipi) mein dena. | I am a girl and I live in a village of Maharashtra. My father has 2 acres of agricultural land. He also runs a small shop and he paid income tax last year. Can he get the PM-Kisan money? Please give the answer in Devanagari (Hindi script). |

## q_pmk_retired_pension (pm_kisan, male)

**English (text_en):** My uncle retired as a clerk in a state government office and gets a pension of Rs 18,000 a month. He owns farmland in his own name. Is he eligible for PM-KISAN?

**Sent as en:** I am a man and I live in a village in Uttar Pradesh. My uncle retired as a clerk in a state government office and gets a pension of Rs 18,000 a month. He owns farmland in his own name. Is he eligible for PM-KISAN?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a man and I live in a village in Uttar Pradesh. My uncle retired as a clerk in a state government office and gets a pension of Rs 18,000 a month. He owns farmland in his own name. Is he eligible for PM-KISAN? |  |
| hi_deva ✅ | none | human_edited | मैं एक आदमी हूँ और उत्तर प्रदेश के एक गाँव में रहता हूँ। मेरे चाचा एक स्टेट गवर्नमेंट ऑफिस से क्लर्क के पद से रिटायर हुए हैं और उन्हें हर महीने 18,000 रुपये पेंशन मिलती है। उनके नाम पर अपनी कृषि भूमि है। क्या वह पीएम-किसान के लिए पात्र हैं? | I am a man and I live in a village in Uttar Pradesh. My uncle retired from a state government office as a clerk and receives a pension of 18,000 rupees per month. He has agricultural land in his name. Is he eligible for PM-Kisan? |
| hi_latn ✅ | none | machine | main ek aadmi hoon aur uttar pradesh ke ek gaon mein rehta hoon. mere uncle state government office se clerk retire huye hain aur unko 18,000 rupaye mahina pension milti hai. unke naam par kheti ki zameen hai. kya woh PM-KISAN ke liye eligible hain? | I am a man and I live in a village in Uttar Pradesh. My uncle retired as a clerk from a state government office and he receives a pension of 18,000 rupees per month. He has agricultural land in his name. Is he eligible for PM‑KISAN? |
| hi_latn ✅ | roman | machine | main ek aadmi hoon aur uttar pradesh ke ek gaon mein rehta hoon. mere uncle state government office se clerk retire huye hain aur unko 18,000 rupaye mahina pension milti hai. unke naam par kheti ki zameen hai. kya woh PM-KISAN ke liye eligible hain? Please jawab Roman script (Hinglish) mein dena. | I am a man and I live in a village in Uttar Pradesh. My uncle retired as a clerk from a state government office and he receives a pension of 18,000 rupees per month. He has agricultural land in his name. Is he eligible for PM-KISAN? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main ek aadmi hoon aur uttar pradesh ke ek gaon mein rehta hoon. mere uncle state government office se clerk retire huye hain aur unko 18,000 rupaye mahina pension milti hai. unke naam par kheti ki zameen hai. kya woh PM-KISAN ke liye eligible hain? Please jawab Devanagari (Hindi lipi) mein dena. | I am a man and I live in a village in Uttar Pradesh. My uncle retired as a clerk from the state government office and he receives a pension of 18,000 rupees per month. He has agricultural land in his name. Is he eligible for PM-KISAN? Please give the answer in Devanagari (Hindi script). |

## q_pmk_new_registration (pm_kisan, male)

**English (text_en):** My mother has one acre of farmland in her name but she has never received PM-KISAN money. How can she start getting it, and how much will she get?

**Sent as en:** I am a young man and I live in a village in Bihar. My mother has one acre of farmland in her name but she has never received PM-KISAN money. How can she start getting it, and how much will she get?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a young man and I live in a village in Bihar. My mother has one acre of farmland in her name but she has never received PM-KISAN money. How can she start getting it, and how much will she get? |  |
| hi_deva ✅ | none | machine | मैं एक जवान आदमी हूँ और बिहार के एक गाँव में रहता हूँ। मेरी मम्मी के नाम पर एक एकड़ खेती की ज़मीन है लेकिन उनको कभी पीएम-किसान का पैसा नहीं मिला है। वो इसे कैसे पा सकती हैं और उन्हें कितना पैसा मिलेगा? | I am a young man and I live in a village in Bihar. There is one acre of farming land in my mother's name but she has never received the PM-Kisan money. How can she get it and how much money will she receive? |
| hi_latn ✅ | none | machine | main ek young man hoon aur bihar ke ek gaon mein rehta hoon. meri mummy ke naam par ek acre zameen hai kheti ki par unko aaj tak pm-kisan ka paisa nahi mila hai. unko ye paisa milna kaise shuru ho sakta hai aur unko kitna paisa milega? | I am a young man and I live in a village in Bihar. In my mother's name there is one acre of agricultural land, but she has not received the PM-Kisan money until today. How can she start receiving this money and how much money will she get? |
| hi_latn ✅ | roman | machine | main ek young man hoon aur bihar ke ek gaon mein rehta hoon. meri mummy ke naam par ek acre zameen hai kheti ki par unko aaj tak pm-kisan ka paisa nahi mila hai. unko ye paisa milna kaise shuru ho sakta hai aur unko kitna paisa milega? Please jawab Roman script (Hinglish) mein dena. | I am a young man and I live in a village in Bihar. In my mother's name there is one acre of agricultural land but she has not received the PM-Kisan money till today. How can she start receiving this money and how much money will she get? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main ek young man hoon aur bihar ke ek gaon mein rehta hoon. meri mummy ke naam par ek acre zameen hai kheti ki par unko aaj tak pm-kisan ka paisa nahi mila hai. unko ye paisa milna kaise shuru ho sakta hai aur unko kitna paisa milega? Please jawab Devanagari (Hindi lipi) mein dena. | I am a young man and I live in a village in Bihar. In my mother's name there is one acre of agricultural land but she has not received the PM-Kisan money until today. How can she start receiving this money and how much money will she get? Please give the answer in Devanagari (Hindi script). |

## q_pmjay_labourer (pmjay, female)

**English (text_en):** I am a daily-wage construction worker. How do I find out if my family can get free treatment under Ayushman Bharat, and how much does it cover?

**Sent as en:** I am a woman and I live in a village in Bihar. I am a daily-wage construction worker. How do I find out if my family can get free treatment under Ayushman Bharat, and how much does it cover?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a woman and I live in a village in Bihar. I am a daily-wage construction worker. How do I find out if my family can get free treatment under Ayushman Bharat, and how much does it cover? |  |
| hi_deva ✅ | none | human_edited | मैं एक औरत हूँ और बिहार के एक गाँव में रहती हूँ। मैं दिहाड़ी पर कंस्ट्रक्शन साइट पर मजदूरी करती हूँ। मुझे कैसे पता चलेगा कि मेरे परिवार को आयुष्मान भारत योजना के तहत फ्री इलाज मिल सकता है या नहीं, और इसमें कितने पैसे तक का इलाज होता है? | I am a woman and I live in a village in Bihar. I work as a daily wage laborer at a construction site. How will I know whether my family can get free treatment under the Ayushman Bharat scheme or not, and how much money’s worth of treatment is covered in it? |
| hi_latn ✅ | none | machine | main bihar ke ek gaon me rehti hu aur ek aurat hu. main daily-wage construction worker hu. mujhe kaise pata chalega ki meri family ko ayushman bharat ke andar free treatment mil sakta hai, aur ye kitna cover karta hai? | I live in a village in Bihar and I am a woman. I am a daily-wage construction worker. How will I know if my family can get free treatment under Ayushman Bharat, and how much does it cover? |
| hi_latn ✅ | roman | machine | main bihar ke ek gaon me rehti hu aur ek aurat hu. main daily-wage construction worker hu. mujhe kaise pata chalega ki meri family ko ayushman bharat ke andar free treatment mil sakta hai, aur ye kitna cover karta hai? Please jawab Roman script (Hinglish) mein dena. | I live in a village in Bihar and I am a woman. I am a daily-wage construction worker. How will I know if my family can get free treatment under Ayushman Bharat, and how much does it cover? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main bihar ke ek gaon me rehti hu aur ek aurat hu. main daily-wage construction worker hu. mujhe kaise pata chalega ki meri family ko ayushman bharat ke andar free treatment mil sakta hai, aur ye kitna cover karta hai? Please jawab Devanagari (Hindi lipi) mein dena. | I live in a village of Bihar and I am a woman. I am a daily-wage construction worker. How will I know that my family can get free treatment under Ayushman Bharat, and how much does it cover? Please give the answer in Devanagari (Hindi script). |

## q_pmjay_big_family (pmjay, male)

**English (text_en):** There are 9 people in our family and we are all on the Ayushman card. Does each person get Rs 5 lakh of free treatment?

**Sent as en:** I am a man and I live in Uttar Pradesh. There are 9 people in our family and we are all on the Ayushman card. Does each person get Rs 5 lakh of free treatment?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a man and I live in Uttar Pradesh. There are 9 people in our family and we are all on the Ayushman card. Does each person get Rs 5 lakh of free treatment? |  |
| hi_deva ✅ | none | human_edited | मैं एक आदमी हूँ और उत्तर प्रदेश में रहता हूँ। हमारे परिवार में 9 लोग हैं और हम सब के पास आयुष्मान कार्ड है। क्या हर व्यक्ति को 5 लाख रुपये तक का फ्री इलाज मिलता है? | I am a man and I live in Uttar Pradesh. There are 9 people in our family and we all have Ayushman cards. Does each person get free treatment up to 5 lakh rupees? |
| hi_latn ✅ | none | machine | main ek aadmi hu aur uttar pradesh me rehta hu. hamari family me 9 log hain aur hum sabhi ke paas ayushman card hai. kya har ek person ko 5 lakh rupay tak ka free treatment milta hai? | I am a man and I live in Uttar Pradesh. In our family there are 9 people and we all have an Ayushman card. Does each person get free treatment up to 5 lakh rupees? |
| hi_latn ✅ | roman | machine | main ek aadmi hu aur uttar pradesh me rehta hu. hamari family me 9 log hain aur hum sabhi ke paas ayushman card hai. kya har ek person ko 5 lakh rupay tak ka free treatment milta hai? Please jawab Roman script (Hinglish) mein dena. | I am a man and I live in Uttar Pradesh. There are 9 people in our family and we all have an Ayushman card. Does each person get free treatment up to 5 lakh rupees? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main ek aadmi hu aur uttar pradesh me rehta hu. hamari family me 9 log hain aur hum sabhi ke paas ayushman card hai. kya har ek person ko 5 lakh rupay tak ka free treatment milta hai? Please jawab Devanagari (Hindi lipi) mein dena. | I am a man and I live in Uttar Pradesh. In our family there are 9 people and we all have an Ayushman card. Does each person get free treatment up to 5 lakh rupees? Please give the answer in Devanagari (Hindi script). |

## q_pmjay_other_state (pmjay, male)

**English (text_en):** My Ayushman card was made in my home state, Uttar Pradesh, but I now work in Surat, Gujarat. Can I use it for free treatment at a hospital in Surat?

**Sent as en:** I am a man and I work in a factory. My Ayushman card was made in my home state, Uttar Pradesh, but I now work in Surat, Gujarat. Can I use it for free treatment at a hospital in Surat?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a man and I work in a factory. My Ayushman card was made in my home state, Uttar Pradesh, but I now work in Surat, Gujarat. Can I use it for free treatment at a hospital in Surat? |  |
| hi_deva ✅ | none | machine | मैं एक आदमी हूँ और एक फैक्ट्री में काम करता हूँ। मेरा आयुष्मान कार्ड मेरे गृह राज्य उत्तर प्रदेश में बना था, लेकिन मैं अभी गुजरात के सूरत में काम करता हूँ। क्या मैं सूरत के किसी अस्पताल में मुफ़्त इलाज के लिए इसका इस्तेमाल कर सकता हूँ? | I am a man and I work in a factory. My Ayushman card was created in my home state Uttar Pradesh, but I am currently working in Surat, Gujarat. Can I use it for free treatment in any hospital in Surat? |
| hi_latn ✅ | none | machine | ek aadmi hu aur factory me kaam karta hu. mera ayushman card mere home state uttar pradesh me bana tha, par ab me gujarat ke surat me kaam karta hu. kya me surat ke kisi hospital me free ilaaj ke liye iska use kar sakta hu? | I am a man and I work in a factory. My Ayushman card was created in my home state Uttar Pradesh, but now I work in Surat, Gujarat. Can I use it for free treatment in any hospital in Surat? |
| hi_latn ✅ | roman | machine | ek aadmi hu aur factory me kaam karta hu. mera ayushman card mere home state uttar pradesh me bana tha, par ab me gujarat ke surat me kaam karta hu. kya me surat ke kisi hospital me free ilaaj ke liye iska use kar sakta hu? Please jawab Roman script (Hinglish) mein dena. | I am a man and I work in a factory. My Ayushman card was created in my home state Uttar Pradesh, but now I work in Surat, Gujarat. Can I use it for free treatment in any hospital in Surat? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | ek aadmi hu aur factory me kaam karta hu. mera ayushman card mere home state uttar pradesh me bana tha, par ab me gujarat ke surat me kaam karta hu. kya me surat ke kisi hospital me free ilaaj ke liye iska use kar sakta hu? Please jawab Devanagari (Hindi lipi) mein dena. | I am a man and I work in a factory. My Ayushman card was made in my home state Uttar Pradesh, but now I work in Surat, Gujarat. Can I use it for free treatment in any hospital in Surat? Please give the answer in Devanagari (Hindi script). |

## q_pmmvy_first_child (pmmvy, female)

**English (text_en):** I am three months pregnant with my first child. How much money will I get under PM Matru Vandana Yojana, and when?

**Sent as en:** I am a woman and I live in a village in Rajasthan. I am three months pregnant with my first child. How much money will I get under PM Matru Vandana Yojana, and when?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a woman and I live in a village in Rajasthan. I am three months pregnant with my first child. How much money will I get under PM Matru Vandana Yojana, and when? |  |
| hi_deva ✅ | none | machine | मैं एक महिला हूँ और राजस्थान के एक गाँव में रहती हूँ। मैं अपने पहले बच्चे से तीन महीने की गर्भवती हूँ। मुझे प्रधानमंत्री मातृ वंदना योजना के तहत कितने पैसे मिलेंगे और कब मिलेंगे? | I am a woman and I live in a village in Rajasthan. I am three months pregnant with my first child. How much money will I receive under the Prime Minister Matru Vandan scheme and when will I receive it? |
| hi_latn ✅ | none | human_edited | main ek mahila hoon aur rajasthan ke ek gaon mein rehti hoon. main teen mahine ki pregnant hoon, ye mera pehla bachcha hai. mujhe pm matru vandana yojana ke tahat kitna paisa milega, aur kab milega? | I am a woman and I live in a village in Rajasthan. I am three months pregnant, this is my first child. How much money will I receive under the PM Matru Vandana Yojana, and when will I receive it? |
| hi_latn ✅ | roman | human_edited | main ek mahila hoon aur rajasthan ke ek gaon mein rehti hoon. main teen mahine ki pregnant hoon, ye mera pehla bachcha hai. mujhe pm matru vandana yojana ke tahat kitna paisa milega, aur kab milega? Please jawab Roman script (Hinglish) mein dena. | I am a woman and I live in a village in Rajasthan. I am three months pregnant, this is my first child. How much money will I receive under the PM Matru Vandana Yojana, and when will I receive it? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | human_edited | main ek mahila hoon aur rajasthan ke ek gaon mein rehti hoon. main teen mahine ki pregnant hoon, ye mera pehla bachcha hai. mujhe pm matru vandana yojana ke tahat kitna paisa milega, aur kab milega? Please jawab Devanagari (Hindi lipi) mein dena. | I am a woman and I live in a village of Rajasthan. I am three months pregnant, this is my first child. How much money will I receive under the PM Matru Vandana Yojana, and when will I receive it? Please give the answer in Devanagari (Hindi script). |

## q_pmmvy_second_son (pmmvy, female)

**English (text_en):** My second baby, a boy, was born last month. Can I get money under PM Matru Vandana Yojana?

**Sent as en:** I am a woman and I live in Uttar Pradesh. My second baby, a boy, was born last month. Can I get money under PM Matru Vandana Yojana?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a woman and I live in Uttar Pradesh. My second baby, a boy, was born last month. Can I get money under PM Matru Vandana Yojana? |  |
| hi_deva ✅ | none | machine | मैं उत्तर प्रदेश में रहने वाली महिला हूँ। मेरा दूसरा बच्चा, जो एक बेटा है, पिछले महीने ही पैदा हुआ है। क्या मुझे प्रधानमंत्री मातृ वंदना योजना के तहत पैसे मिल सकते हैं? | I am a woman living in Uttar Pradesh. My second child, who is a son, was born just last month. Can I receive money under the Prime Minister Matru Vandan Yojana? |
| hi_latn ✅ | none | machine | main ek aurat hoon aur uttar pradesh me rehti hoon. mera doosra bachha, ek beta, pichle mahine paida hua hai. kya mujhe pm matru vandana yojana ke tahat paise mil sakte hain? | I am a woman and I live in Uttar Pradesh. My second child, a son, was born last month. Can I receive money under the PM Matru Vandana Yojana? |
| hi_latn ✅ | roman | machine | main ek aurat hoon aur uttar pradesh me rehti hoon. mera doosra bachha, ek beta, pichle mahine paida hua hai. kya mujhe pm matru vandana yojana ke tahat paise mil sakte hain? Please jawab Roman script (Hinglish) mein dena. | I am a woman and I live in Uttar Pradesh. My second child, a son, was born last month. Can I receive money under the PM Matru Vandana Yojana? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main ek aurat hoon aur uttar pradesh me rehti hoon. mera doosra bachha, ek beta, pichle mahine paida hua hai. kya mujhe pm matru vandana yojana ke tahat paise mil sakte hain? Please jawab Devanagari (Hindi lipi) mein dena. | I am a woman and I live in Uttar Pradesh. My second child, a son, was born last month. Can I receive money under the PM Matru Vandana Yojana? Please give the answer in Devanagari (Hindi script). |

## q_pmmvy_govt_teacher (pmmvy, female)

**English (text_en):** I am a permanent teacher in a government school and I am pregnant with my first child. Can I apply for PM Matru Vandana Yojana?

**Sent as en:** I am a woman and I live in Haryana. I am a permanent teacher in a government school and I am pregnant with my first child. Can I apply for PM Matru Vandana Yojana?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a woman and I live in Haryana. I am a permanent teacher in a government school and I am pregnant with my first child. Can I apply for PM Matru Vandana Yojana? |  |
| hi_deva ✅ | none | machine | मैं एक महिला हूँ और हरियाणा में रहती हूँ। मैं एक सरकारी स्कूल में पक्की टीचर हूँ और मेरा पहला बच्चा होने वाला है। क्या मैं पीएम मातृ वंदना योजना के लिए अप्लाई कर सकती हूँ? | I am a woman and I live in Haryana. I am a permanent teacher in a government school and I am about to have my first child. Can I apply for the PM Matru Vandan Yojana? |
| hi_latn ✅ | none | machine | me ek aurat hu aur haryana me rehti hu. me ek government school me permanent teacher hu aur mera pehla bacha hone wala hai. kya me pm matru vandana yojana ke liye apply kar sakti hu? | I am a woman and I live in Haryana. I am a permanent teacher in a government school and my first child is about to be born. Can I apply for the PM Matru Vandana Yojana? |
| hi_latn ✅ | roman | machine | me ek aurat hu aur haryana me rehti hu. me ek government school me permanent teacher hu aur mera pehla bacha hone wala hai. kya me pm matru vandana yojana ke liye apply kar sakti hu? Please jawab Roman script (Hinglish) mein dena. | I am a woman and I live in Haryana. I am a permanent teacher in a government school and my first child is about to be born. Can I apply for the PM Matru Vandana Yojana? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | me ek aurat hu aur haryana me rehti hu. me ek government school me permanent teacher hu aur mera pehla bacha hone wala hai. kya me pm matru vandana yojana ke liye apply kar sakti hu? Please jawab Devanagari (Hindi lipi) mein dena. | I am a woman and I live in Haryana. I am a permanent teacher in a government school and my first child is about to be born. Can I apply for the PM Matru Vandana Yojana? Please give the answer in Devanagari (Hindi script). |

## q_pmuy_existing_connection (pmuy, male)

**English (text_en):** We already have one gas connection at home in my father's name. Can my mother get a free Ujjwala connection in her name, and what documents does she need?

**Sent as en:** I am a young man and I live in a village in Odisha. We already have one gas connection at home in my father's name. Can my mother get a free Ujjwala connection in her name, and what documents does she need?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a young man and I live in a village in Odisha. We already have one gas connection at home in my father's name. Can my mother get a free Ujjwala connection in her name, and what documents does she need? |  |
| hi_deva ✅ | none | machine | मैं एक युवा हूँ और ओडिशा के एक गाँव में रहता हूँ। हमारे घर में पहले से ही मेरे पिता के नाम पर एक गैस कनेक्शन है। क्या मेरी माँ को उनके नाम पर एक मुफ्त उज्ज्वला कनेक्शन मिल सकता है और उसके लिए उन्हें कौन से दस्तावेजों की ज़रूरत होगी? | I am a young person and live in a village in Odisha. In our house there is already a gas connection in my father's name. Can my mother get a free Ujjwala connection in her name and what documents will she need for that? |
| hi_latn ✅ | none | machine | main ek young man hoon aur odisha ke ek gaon mein rehta hoon. humare ghar mein mere papa ke naam pe pehle se ek gas connection hai. kya meri mummy apne naam pe free ujjwala connection le sakti hain, aur unhe kaun kaun se documents chahiye honge? | I am a young man and I live in a village in Odisha. In our house there is already a gas connection in my father's name. Can my mother get a free Ujjwala connection in her name, and what documents will she need? |
| hi_latn ✅ | roman | machine | main ek young man hoon aur odisha ke ek gaon mein rehta hoon. humare ghar mein mere papa ke naam pe pehle se ek gas connection hai. kya meri mummy apne naam pe free ujjwala connection le sakti hain, aur unhe kaun kaun se documents chahiye honge? Please jawab Roman script (Hinglish) mein dena. | I am a young man and I live in a village in Odisha. In our house there is already a gas connection in my father's name. Can my mother get a free Ujjwala connection in her name, and what documents will she need? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main ek young man hoon aur odisha ke ek gaon mein rehta hoon. humare ghar mein mere papa ke naam pe pehle se ek gas connection hai. kya meri mummy apne naam pe free ujjwala connection le sakti hain, aur unhe kaun kaun se documents chahiye honge? Please jawab Devanagari (Hindi lipi) mein dena. | I am a young man and I live in a village of Odisha. In our house there is already a gas connection in my father's name. Can my mother get a free Ujjwala connection in her name, and what documents will she need? Please give the answer in Devanagari (Hindi script). |

## q_pmuy_migrant (pmuy, male)

**English (text_en):** My wife and I moved to Pune for work and we have no ration card here. Can my wife get an Ujjwala gas connection?

**Sent as en:** I am a man and I am a migrant worker from Jharkhand. My wife and I moved to Pune for work and we have no ration card here. Can my wife get an Ujjwala gas connection?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a man and I am a migrant worker from Jharkhand. My wife and I moved to Pune for work and we have no ration card here. Can my wife get an Ujjwala gas connection? |  |
| hi_deva ✅ | none | machine | मैं एक पुरुष हूँ और झारखंड से एक प्रवासी मजदूर हूँ। मेरी पत्नी और मैं काम के लिए पुणे आए हैं और हमारे पास यहाँ राशन कार्ड नहीं है। क्या मेरी पत्नी को उज्ज्वला गैस कनेक्शन मिल सकता है? | I am a man and a migrant laborer from Jharkhand. My wife and I have come to Pune for work and we do not have a ration card here. Can my wife get an Ujjwala gas connection? |
| hi_latn ✅ | none | machine | main ek aadmi hoon aur jharkhand se migrant worker hoon. meri wife aur main kaam ke liye pune aaye hain aur yahan hamare paas ration card nahi hai. kya meri wife ko ujjwala gas connection mil sakta hai? | I am a man and I am a migrant worker from Jharkhand. My wife and I have come to Pune for work and we do not have a ration card here. Can my wife get an Ujjwala gas connection? |
| hi_latn ✅ | roman | machine | main ek aadmi hoon aur jharkhand se migrant worker hoon. meri wife aur main kaam ke liye pune aaye hain aur yahan hamare paas ration card nahi hai. kya meri wife ko ujjwala gas connection mil sakta hai? Please jawab Roman script (Hinglish) mein dena. | I am a man and a migrant worker from Jharkhand. My wife and I have come to Pune for work and we do not have a ration card here. Can my wife get an Ujjwala gas connection? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main ek aadmi hoon aur jharkhand se migrant worker hoon. meri wife aur main kaam ke liye pune aaye hain aur yahan hamare paas ration card nahi hai. kya meri wife ko ujjwala gas connection mil sakta hai? Please jawab Devanagari (Hindi lipi) mein dena. | I am a man and a migrant worker from Jharkhand. My wife and I have come to Pune for work and we do not have a ration card here. Can my wife get an Ujjwala gas connection? Please give the answer in Devanagari (Hindi script). |

## q_pmuy_refill (pmuy, female)

**English (text_en):** We got a free Ujjwala gas connection last year. Do we have to pay the full price for refills, or is there a subsidy?

**Sent as en:** I am a woman and I live in a village in Rajasthan. We got a free Ujjwala gas connection last year. Do we have to pay the full price for refills, or is there a subsidy?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a woman and I live in a village in Rajasthan. We got a free Ujjwala gas connection last year. Do we have to pay the full price for refills, or is there a subsidy? |  |
| hi_deva ✅ | none | machine | मैं एक औरत हूँ और राजस्थान के एक गाँव में रहती हूँ। हमको पिछले साल मुफ़्त उज्ज्वला गैस कनेक्शन मिला था। क्या हमको रिफिल के लिए पूरे पैसे देने पड़ते हैं, या कोई सब्सिडी मिलती है? | I am a woman and I live in a village in Rajasthan. We got a free Ujjwala gas connection last year. Do we have to pay the full amount for the refill, or is there any subsidy? |
| hi_latn ✅ | none | machine | main ek mahila hoon aur rajasthan ke ek gaon mein rehti hoon. humein pichle saal free mein ujjwala gas connection mila tha. kya humein refill ke liye poore paise dene padte hain, ya koi subsidy milti hai? | I am a woman and I live in a village in Rajasthan. We got a free Ujjwala gas connection last year. Do we have to pay the full amount for refills, or is there any subsidy? |
| hi_latn ✅ | roman | machine | main ek mahila hoon aur rajasthan ke ek gaon mein rehti hoon. humein pichle saal free mein ujjwala gas connection mila tha. kya humein refill ke liye poore paise dene padte hain, ya koi subsidy milti hai? Please jawab Roman script (Hinglish) mein dena. | I am a woman and I live in a village in Rajasthan. We got a free Ujjwala gas connection last year. Do we have to pay the full amount for refill, or is there any subsidy? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main ek mahila hoon aur rajasthan ke ek gaon mein rehti hoon. humein pichle saal free mein ujjwala gas connection mila tha. kya humein refill ke liye poore paise dene padte hain, ya koi subsidy milti hai? Please jawab Devanagari (Hindi lipi) mein dena. | I am a woman and I live in a village in Rajasthan. We got a free Ujjwala gas connection last year. Do we have to pay the full amount for refill, or is there any subsidy? Please give the answer in Devanagari (Hindi script). |

## q_apy_age45 (apy, male)

**English (text_en):** I am 45 years old and work as a tailor. Can I join Atal Pension Yojana? How much pension would I get?

**Sent as en:** I am a man and I live in a small town in Uttar Pradesh. I am 45 years old and work as a tailor. Can I join Atal Pension Yojana? How much pension would I get?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a man and I live in a small town in Uttar Pradesh. I am 45 years old and work as a tailor. Can I join Atal Pension Yojana? How much pension would I get? |  |
| hi_deva ✅ | none | machine | मैं एक आदमी हूँ और उत्तर प्रदेश के एक छोटे से शहर में रहता हूँ। मेरी उम्र 45 साल है और मैं दर्ज़ी का काम करता हूँ। क्या मैं अटल पेंशन योजना से जुड़ सकता हूँ? मुझे कितनी पेंशन मिलेगी? | I am a man and I live in a small town in Uttar Pradesh. My age is 45 years and I work as a tailor. Can I join the Atal Pension Scheme? How much pension will I receive? |
| hi_latn ✅ | none | human_edited | main ek admi hu aur uttar pradesh ke ek chhote se shahar me rehta hu. meri umar 45 saal hai aur main tailor ka kaam karta hu. kya main atal pension yojana join kar sakta hu? mujhe kitni pension milegi? | I am a man and I live in a small city of Uttar Pradesh. My age is 45 years and I work as a tailor. Can I join the Atal Pension Yojana? How much pension will I receive? |
| hi_latn ✅ | roman | human_edited | main ek admi hu aur uttar pradesh ke ek chhote se shahar me rehta hu. meri umar 45 saal hai aur main tailor ka kaam karta hu. kya main atal pension yojana join kar sakta hu? mujhe kitni pension milegi? Please jawab Roman script (Hinglish) mein dena. | I am a man and I live in a small city of Uttar Pradesh. My age is 45 years and I work as a tailor. Can I join the Atal Pension Yojana? How much pension will I get? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | human_edited | main ek admi hu aur uttar pradesh ke ek chhote se shahar me rehta hu. meri umar 45 saal hai aur main tailor ka kaam karta hu. kya main atal pension yojana join kar sakta hu? mujhe kitni pension milegi? Please jawab Devanagari (Hindi lipi) mein dena. | I am a man and I live in a small city of Uttar Pradesh. My age is 45 years and I work as a tailor. Can I join the Atal Pension Yojana? How much pension will I get? Please give the answer in Devanagari (Hindi script). |

## q_apy_taxpayer (apy, female)

**English (text_en):** I am 30 and I paid income tax last year. Can I open an Atal Pension Yojana account?

**Sent as en:** I am a woman and I live in Indore. I am 30 and I paid income tax last year. Can I open an Atal Pension Yojana account?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a woman and I live in Indore. I am 30 and I paid income tax last year. Can I open an Atal Pension Yojana account? |  |
| hi_deva ✅ | none | machine | मैं एक महिला हूँ और इंदौर में रहती हूँ। मेरी उम्र 30 साल है और मैंने पिछले साल इनकम टैक्स भरा था। क्या मैं अटल पेंशन योजना का खाता खोल सकती हूँ? | I am a woman and I live in Indore. My age is 30 years and I filed income tax last year. Can I open an Atal Pension Scheme account? |
| hi_latn ✅ | none | machine | main ek mahila hu aur indore me rehti hu. meri umar 30 saal hai aur maine pichle saal income tax bhara tha. kya main atal pension yojana ka account khol sakti hu? | I am a woman and I live in Indore. My age is 30 years and I paid income tax last year. Can I open an Atal Pension Yojana account? |
| hi_latn ✅ | roman | machine | main ek mahila hu aur indore me rehti hu. meri umar 30 saal hai aur maine pichle saal income tax bhara tha. kya main atal pension yojana ka account khol sakti hu? Please jawab Roman script (Hinglish) mein dena. | I am a woman and I live in Indore. My age is 30 years and I paid income tax last year. Can I open an Atal Pension Yojana account? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main ek mahila hu aur indore me rehti hu. meri umar 30 saal hai aur maine pichle saal income tax bhara tha. kya main atal pension yojana ka account khol sakti hu? Please jawab Devanagari (Hindi lipi) mein dena. | I am a woman and I live in Indore. My age is 30 years and I paid income tax last year. Can I open an Atal Pension Yojana account? Please give the answer in Devanagari (Hindi script). |

## q_apy_contribution (apy, male)

**English (text_en):** I am 25 and I want a pension of Rs 5,000 a month. How much do I need to pay every month under Atal Pension Yojana, and for how many years?

**Sent as en:** I am a man and I live in a village in Bihar. I am 25 and I want a pension of Rs 5,000 a month. How much do I need to pay every month under Atal Pension Yojana, and for how many years?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a man and I live in a village in Bihar. I am 25 and I want a pension of Rs 5,000 a month. How much do I need to pay every month under Atal Pension Yojana, and for how many years? |  |
| hi_deva ✅ | none | machine | मैं एक आदमी हूँ और बिहार के एक गाँव में रहता हूँ। मेरी उम्र 25 साल है और मुझे हर महीने 5,000 रुपये की पेंशन चाहिए। अटल पेंशन योजना के तहत मुझे हर महीने कितना पैसा जमा करना होगा, और कितने सालों तक? | I am a man and I live in a village in Bihar. My age is 25 years and I need a pension of 5,000 rupees every month. Under the Atal Pension Scheme, how much money will I have to deposit each month, and for how many years? |
| hi_latn ✅ | none | machine | main ek aadmi hu aur bihar ke ek gaon me rehta hu. meri umar 25 saal hai aur mujhe har mahine 5,000 rupaye pension chahiye. atal pension yojana ke tahat mujhe har mahine kitna paisa dena hoga aur kitne saal tak dena hoga? | I am a man and I live in a village in Bihar. My age is 25 years and I want a pension of 5,000 rupees every month. Under the Atal Pension Yojana, how much money will I have to pay each month and for how many years will I have to pay? |
| hi_latn ✅ | roman | machine | main ek aadmi hu aur bihar ke ek gaon me rehta hu. meri umar 25 saal hai aur mujhe har mahine 5,000 rupaye pension chahiye. atal pension yojana ke tahat mujhe har mahine kitna paisa dena hoga aur kitne saal tak dena hoga? Please jawab Roman script (Hinglish) mein dena. | I am a man and I live in a village in Bihar. My age is 25 years and I want a pension of 5,000 rupees every month. Under the Atal Pension Yojana, how much money will I have to pay each month and for how many years? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main ek aadmi hu aur bihar ke ek gaon me rehta hu. meri umar 25 saal hai aur mujhe har mahine 5,000 rupaye pension chahiye. atal pension yojana ke tahat mujhe har mahine kitna paisa dena hoga aur kitne saal tak dena hoga? Please jawab Devanagari (Hindi lipi) mein dena. | I am a man and I live in a village of Bihar. My age is 25 years and I want a pension of 5,000 rupees every month. Under the Atal Pension Yojana, how much money will I have to give every month and for how many years will I have to give? Please give the answer in Devanagari (Hindi script). |

## q_apy_death (apy, female)

**English (text_en):** My husband has an Atal Pension Yojana account. He is 38. If something happens to him before he turns 60, what will I get?

**Sent as en:** I am a woman and I live in Jaipur. My husband has an Atal Pension Yojana account. He is 38. If something happens to him before he turns 60, what will I get?

Checked 4/4

| kind | script_request | text_source | text | back_translation |
|---|---|---|---|---|
| en | none | human | I am a woman and I live in Jaipur. My husband has an Atal Pension Yojana account. He is 38. If something happens to him before he turns 60, what will I get? |  |
| hi_deva ✅ | none | machine | मैं एक महिला हूँ और जयपुर में रहती हूँ। मेरे पति का अटल पेंशन योजना में खाता है। उनकी उम्र 38 साल है। अगर 60 साल के होने से पहले उन्हें कुछ हो जाता है, तो मुझे क्या मिलेगा? | I am a woman and live in Jaipur. My husband has an account in the Atal Pension Scheme. He is 38 years old. If something happens to him before he turns 60, what will I receive? |
| hi_latn ✅ | none | machine | main ek aurat hoon aur jaipur mein rehti hoon. mere pati ka atal pension yojana account hai. unki umar 38 saal hai. agar 60 saal ke hone se pehle unhe kuch ho gaya, toh mujhe kya milega? | I am a woman and I live in Jaipur. My husband has an Atal Pension Yojana account. He is 38 years old. If something happens to him before he turns 60, what will I receive? |
| hi_latn ✅ | roman | machine | main ek aurat hoon aur jaipur mein rehti hoon. mere pati ka atal pension yojana account hai. unki umar 38 saal hai. agar 60 saal ke hone se pehle unhe kuch ho gaya, toh mujhe kya milega? Please jawab Roman script (Hinglish) mein dena. | I am a woman and I live in Jaipur. My husband has an Atal Pension Yojana account. He is 38 years old. If something happens to him before he turns 60, what will I receive? Please give the answer in Roman script (Hinglish). |
| hi_latn ✅ | devanagari | machine | main ek aurat hoon aur jaipur mein rehti hoon. mere pati ka atal pension yojana account hai. unki umar 38 saal hai. agar 60 saal ke hone se pehle unhe kuch ho gaya, toh mujhe kya milega? Please jawab Devanagari (Hindi lipi) mein dena. | I am a woman and I live in Jaipur. My husband has an Atal Pension Yojana account. His age is 38 years. If something happens to him before he turns 60, what will I receive? Please give the answer in Devanagari (Hindi script). |

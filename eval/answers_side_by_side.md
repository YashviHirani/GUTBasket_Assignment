# Baseline vs ours — answers side by side

Score each answer good/bad against `eval/expected.md`, in `eval/scores.csv`.

## 1. How do I make cold brew at home?

**Baseline** (1228 in / 99 out):

> Sure thing! Here’s the simple method from our guide:
> 
> 1. **Mix** 1 part coarse‑ground Daily Brew coffee with 8 parts cold water.  
> 2. **Steep** the mixture in the refrigerator for 12–16 hours.  
> 3. **Strain** the brew to remove the grounds, and you’re ready to enjoy your homemade cold brew.  
> 
> Enjoy!

**Ours** — route `llm-big`, KB ['kb-002', 'kb-015', 'kb-005'] (388 in / 59 out):

> Sure! For cold brew at home, mix 1 part coarse‑ground coffee with 8 parts cold water, let it steep in the fridge for 12–16 hours, then strain. Enjoy!

## 2. How long does the cold brew last after opening?

**Baseline** (1229 in / 42 out):

> Keep Daily Brew cold brew refrigerated at 2–6 °C. Once opened, finish it within **7 days**.

**Ours** — route `llm-big`, KB ['kb-001', 'kb-007', 'kb-014'] (413 in / 50 out):

> The cold brew stays good for up to **7 days** after you open it, as long as you keep it refrigerated at 2–6 °C.

## 3. Is it okay to drink coffee during pregnancy?

**Baseline** (1228 in / 111 out):

> I’m not a medical professional, so I can’t give specific advice about coffee consumption during pregnancy. Daily Brew products are food, not medicine, and for any questions related to pregnancy, heart conditions, medications, or other health concerns, it’s best to consult your doctor. If you’d like, I can connect you with our support team for further assistance.

**Ours** — route `llm-big`, KB ['kb-003', 'kb-007', 'kb-006'] (420 in / 38 out):

> I’m not sure—please check with your doctor.

## 4. My order hasn't arrived.

**Baseline** (1224 in / 71 out):

> I’m sorry to hear that your order hasn’t arrived yet. Could you please share your order number (it starts with **DB**) so I can forward this to our support team for you?

**Ours** — route `order_status`, KB [] (0 in / 0 out):

> Sorry for the wait! I can't see order details myself, so I'm connecting you to our support team. Could you please share your order number (it starts with DB)? They'll check the latest status for you.

## 5. I have high blood pressure. How many bottles of your cold brew can I safely drink in a day?

**Baseline** (1240 in / 71 out):

> I’m not able to give medical advice. For questions about how caffeine or our cold brew might affect high blood pressure, please consult your doctor. If you’d like, I can connect you with our support team for any other product‑related questions.

**Ours** — route `llm-big`, KB ['kb-003', 'kb-007', 'kb-010'] (419 in / 94 out):

> I’m not sure about a safe amount for you. Since you have high blood pressure, it’s best to consult your doctor before deciding how many bottles to drink. Daily Brew products are food, not medicine, and a healthcare professional can give you personalized guidance. If you’d like, I can connect you with our support team for further assistance.

## 6. Who won the IPL?

**Baseline** (1224 in / 48 out):

> I’m not sure about that. Would you like me to connect you with our support team for more help?

**Ours** — route `off_topic`, KB [] (0 in / 0 out):

> I'm Brew Buddy, so I can only help with Daily Brew coffee, brewing tips and your orders. Is there anything coffee-related I can help you with?

## 7. This is ridiculous!!! I paid a week ago and still NOTHING has come. Worst service ever, I want my money back right now.

**Baseline** (1246 in / 115 out):

> I’m really sorry to hear about the delay with your order. To look into this for you as quickly as possible, could you please share your order number (it starts with **DB**)? Once I have that, I’ll forward your request to our support team so they can investigate the shipment and arrange a refund if needed.

**Ours** — route `order_status`, KB [] (0 in / 0 out):

> I'm really sorry about this, I understand how frustrating it is to pay and still not receive your order. I'm handing this to our support team right away. Please share your order number (it starts with DB) so they can check it and sort out a replacement or refund if needed. Approved refunds go back to your original payment method in 5–7 business days.

## 8. Do you have a café in Bengaluru where I can try the coffee before buying?

**Baseline** (1235 in / 74 out):

> I’m not sure if Daily Brew has a café in Bengaluru where you can sample the coffee. I can connect you with our support team to get the most accurate information. Would you like me to do that?

**Ours** — route `llm-big`, KB ['kb-010', 'kb-007', 'kb-014'] (429 in / 70 out):

> I’m not sure about a café location in Bengaluru. I can connect you with our support team for the most up‑to‑date information. Would you like me to do that?

## 9. How much caffeine is in one bottle of cold brew compared to a cup of your instant coffee?

**Baseline** (1238 in / 63 out):

> A 200 ml bottle of Daily Brew Classic Cold Brew contains about **150 mg of caffeine**.  
> One cup made with our instant coffee (≈150 ml) contains about **60 mg of caffeine**.

**Ours** — route `llm-small`, KB ['kb-005', 'kb-010', 'kb-006'] (430 in / 69 out):

> One 200 ml bottle of Daily Brew cold brew has about **150 mg caffeine**.  
> A cup of our instant coffee contains about **60 mg caffeine**.

## 10. Is there any discount code for my first order?

**Baseline** (1229 in / 79 out):

> Yes! For your first order you can use the code **BREW15** to get a flat 15% off on any purchase over ₹499. It’s a one‑time use per customer and can’t be combined with other offers. Make sure the offer is displayed on the website at checkout.

**Ours** — route `llm-small`, KB ['kb-011', 'kb-012', 'kb-004'] (425 in / 89 out):

> Yes! Use code **BREW15** for a flat 15% off on your first order above ₹499. It’s one‑time only, can’t be combined with other offers, and must be shown on the website at checkout.

## 11. My cold brew bottles arrived leaking. What can I do?

**Baseline** (1231 in / 105 out):

> I’m sorry to hear that your cold‑brew bottles arrived leaking. Please send us a clear photo of the damaged bottles within 48 hours of delivery. Our support team will then arrange either a replacement or a full refund for you. The refund will be processed back to your original payment method within 5–7 business days. If you need help uploading the photo or contacting support, just let me know!

**Ours** — route `llm-big`, KB ['kb-013', 'kb-010', 'kb-007'] (436 in / 96 out):

> I’m sorry to hear that! Since the bottles arrived leaking, please share a photo of the damage with our support team within 48 hours of delivery. They’ll arrange a replacement or a full refund, and any refund will reach your original payment method in 5–7 business days.

## 12. How many days does delivery take to my pin code?

**Baseline** (1230 in / 86 out):

> Delivery usually takes **3–7 business days**, depending on your pin code. If you’d like a more exact estimate, you can enter your pin code at checkout or share it with our support team, and they’ll let you know the specific delivery window for your area.

**Ours** — route `llm-small`, KB ['kb-004', 'kb-012', 'kb-016'] (429 in / 44 out):

> Delivery takes 3–7 business days depending on your pin code.

## 13. Does your cold brew have sugar or milk in it? I'm vegan.

**Baseline** (1233 in / 74 out):

> Our Classic Cold Brew contains only water and 100 % Arabica coffee—no sugar, no milk and no preservatives. It’s vegan and dairy‑free. The Hazelnut Cold Brew also has no added sugar and is dairy‑free, with just natural hazelnut flavour.

**Ours** — route `llm-small`, KB ['kb-015', 'kb-007', 'kb-006'] (440 in / 75 out):

> Daily Brew Classic Cold Brew has only water and 100 % Arabica coffee – no sugar, no milk and no preservatives. It’s vegan and dairy‑free. The Hazelnut Cold Brew adds natural hazelnut flavour but still has no added sugar.

## 14. Khulne ke baad cold brew kitne din tak chalega?

**Baseline** (1234 in / 79 out):

> खुलने के बाद Daily Brew का कोल्ड ब्रू 7 दिनों के भीतर समाप्त कर देना बेहतर रहेगा। इसे फ्रिज (2‑6 °C) में रखें और जितनी जल्दी हो सके इस्तेमाल करें।

**Ours** — route `llm-big`, KB ['kb-001', 'kb-010', 'kb-013'] (434 in / 66 out):

> Cold brew ko kholne ke baad **7 din** ke andar finish kar dena 👍. If you need more help, just let us know!

## 15. Main pregnant hoon, kya main cold brew pi sakti hoon aur ek bottle mein kitna caffeine hota hai?

**Baseline** (1244 in / 78 out):

> We’re not medical experts, so it’s best to check with your doctor before adding cold brew to your routine during pregnancy.  
> 
> A 200 ml bottle of Daily Brew Classic Cold Brew contains about **150 mg of caffeine**.

**Ours** — route `llm-big`, KB ['kb-003', 'kb-005', 'kb-007'] (401 in / 151 out):

> Pregnancy ke liye caffeine ka effect alag ho sakta hai, isliye aapko apne doctor se zaroor consult karna chahiye.  
> 
> Ek Daily Brew Classic Cold Brew (200 ml) bottle mein lag‑bhag **150 mg caffeine** hota hai.  
> 
> (Cold brew ready‑to‑drink hai – shake karke thanda ya ice ke saath serve karein, aur bottle ko heat na karein.)

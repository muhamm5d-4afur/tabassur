from analyzer import analyze

CASES = [
    ("تنبيه عاجل: سيتم إغلاق حسابك خلال 24 ساعة، أدخل كلمة السر ورمز التحقق الآن http://bank-secure.xyz", "message", 60),
    ("مبروك ربحت جائزة، ادفع رسوم الاستلام عبر bit.ly/win-now", "message", 50),
    ("Urgent: your account will be closed, enter your password and verification code http://paypal-check.click", "message", 60),
    ("Bankanızdan acil bildirim: hesabınız kapatılacak, şifrenizi ve doğrulama kodunu hemen girin", "message", 50),
    ("أهلا محمد اجتماع الفريق تأجل إلى الخميس، أرسل الملخص عندما تنتهي", "message", 40),
    ("Hi, the team meeting moved to Thursday, see you at university", "message", 40),
    ("Merhaba, toplantı perşembe gününe alındı, üniversitede görüşürüz", "message", 40),
    ("http://192.168.4.21/login", "link", 30),
]


def main():
    for text, mode, threshold in CASES:
        r = analyze(text, mode)
        print(r["score"], r["verdict"], "|", text[:55])
        if threshold >= 50:
            assert r["score"] >= threshold, text
        else:
            assert r["score"] <= threshold + 25, text
    print("all ok")


if __name__ == "__main__":
    main()

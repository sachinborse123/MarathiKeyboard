मराठी लेखन कीबोर्ड v2 - APK बनवण्याच्या पायऱ्या (फोल्डर अपलोड न करता)

फक्त 2 गोष्टी करायच्या आहेत. हे ZIP मध्ये 2 फाईल्स आहेत:
  make_project.py   (संपूर्ण प्रोजेक्ट याच्या आत आहे)
  build.yml         (APK बनवण्याची सूचना)

1) GitHub repository उघडा (जुनी फाईल्स तशीच राहू द्या).
2) Add file > Upload files > फक्त make_project.py ड्रॅग करा > Commit changes.
3) Add file > Create new file. वरच्या नावाच्या चौकटीत हे टाइप करा:
       .github/workflows/build.yml
   (जुनी build.yml आधीच असेल तर तीच उघडून Edit करा आणि मजकूर बदला.)
   build.yml फाईल Notepad मध्ये उघडा, सगळा मजकूर कॉपी करून तिथे पेस्ट करा > Commit changes.
4) Actions टॅब > "Build APK" पूर्ण होण्याची (हिरवा टिक) वाट पाहा, 3-5 मिनिटे.
5) त्यावर क्लिक करा > खाली Artifacts > MarathiLekhan-APK डाउनलोड करा > ZIP उघडा > app-debug.apk फोनवर पाठवून इन्स्टॉल करा.
6) फोनवर "मराठी लेखन" अॅप उघडा > दोन बटणे दाबून कीबोर्ड चालू करा आणि निवडा.

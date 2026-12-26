"""Original bilingual sample content for the demo campus.

These examples are not an actual university syllabus or actual deadlines.
"""

# Additional courses use the same scoped materials and AI/quiz workflows as SE101.
SAMPLE_COURSES = (
    {
        "code": "DB201",
        "title": "Database Systems",
        "title_ar": "أنظمة قواعد البيانات",
        "lecture_title": "Sample database fundamentals",
        "lecture": (
            "A relational database stores data in tables with rows and columns. "
            "A primary key uniquely identifies a row. A foreign key references a primary key in another table. "
            "Normalization organizes data to reduce redundancy and update anomalies. "
            "An SQL SELECT statement retrieves rows from one or more tables. "
            "A JOIN combines related rows from multiple tables using a condition. "
            "A transaction groups operations into one unit of work. Atomicity means every operation in a transaction succeeds or none does. "
            "An index can speed up reads but has storage and write costs. "
            "\n\nتخزن قاعدة البيانات العلائقية البيانات في جداول تتكون من صفوف وأعمدة. "
            "يميز المفتاح الأساسي كل صف بصورة فريدة. ويربط المفتاح الخارجي جدولاً بجدول آخر. "
            "تقلل عملية التطبيع من تكرار البيانات. تستخدم عبارة SELECT لاسترجاع البيانات وتستخدم JOIN لربط الجداول. "
            "المعاملة مجموعة من العمليات التي يتم تنفيذها كوحدة واحدة، والفهرس يساعد على تسريع البحث."
        ),
        "assignment_title": "Sample database design exercise",
        "assignment": (
            "Practice exercise: model a small library database. Identify tables, primary keys and foreign keys. "
            "Draw the relationships and explain why your design avoids duplicate data. "
            "تمرين تدريبي: نمذج قاعدة بيانات لمكتبة صغيرة وحدد الجداول والمفاتيح والعلاقات. اشرح أسباب اختياراتك."
        ),
        "notice_title": "Database design practice",
        "notice_title_ar": "تدريب تصميم قواعد البيانات",
        "notice_body": "Sample announcement: review primary and foreign keys before starting the library database exercise.",
        "notice_body_ar": "إعلان تجريبي: راجع المفاتيح الأساسية والخارجية قبل البدء بتمرين تصميم قاعدة بيانات المكتبة.",
        "event_title": "Database design worksheet",
        "event_title_ar": "ورقة عمل تصميم قواعد البيانات",
        "event_description": "Sample deadline: identify entities, keys and relationships for the library exercise.",
        "event_description_ar": "موعد تجريبي: حدد الكيانات والمفاتيح والعلاقات في تمرين المكتبة.",
        "event_offset": 2,
        "event_kind": "assignment",
    },
    {
        "code": "WEB202",
        "title": "Web Development",
        "title_ar": "تطوير الويب",
        "lecture_title": "Sample web fundamentals",
        "lecture": (
            "HTML describes the structure and content of a web document. CSS controls presentation and layout. "
            "JavaScript can update the document in response to user actions. HTTP defines how clients request and receive resources. "
            "A GET request normally retrieves a representation, while a POST request submits data. "
            "Responsive design adapts a layout to different screen sizes. "
            "Semantic HTML helps assistive technologies understand page structure. "
            "Server-side input validation is necessary even when the browser validates fields. "
            "\n\nتحدد HTML بنية صفحة الويب، وتتحكم CSS في مظهرها وتنسيقها. "
            "تتيح JavaScript التفاعل مع المستخدم. يحدد HTTP كيفية تبادل الطلبات والاستجابات. "
            "يسترجع GET البيانات بينما يرسل POST البيانات. يتكيف التصميم المتجاوب مع أحجام الشاشات المختلفة، "
            "ويساعد استخدام العناصر الدلالية على تحسين إمكانية الوصول. يجب التحقق من المدخلات على الخادم أيضاً."
        ),
        "assignment_title": "Sample accessible web exercise",
        "assignment": (
            "Practice exercise: sketch a responsive course homepage. Include semantic navigation, labeled form controls and keyboard access. "
            "Explain the layout on a phone and desktop. "
            "تمرين تدريبي: ارسم مخطط صفحة مقرر متجاوبة مع عناصر تنقل دلالية وحقول معنونة وإمكانية الاستخدام بلوحة المفاتيح."
        ),
        "notice_title": "Responsive layout review",
        "notice_title_ar": "مراجعة التصميم المتجاوب",
        "notice_body": "Sample announcement: review semantic HTML and test layouts at both mobile and desktop widths.",
        "notice_body_ar": "إعلان تجريبي: راجع عناصر HTML الدلالية واختبر التصميم على الهاتف والحاسوب.",
        "event_title": "Responsive design exercise",
        "event_title_ar": "تمرين التصميم المتجاوب",
        "event_description": "Sample deadline: compare a homepage layout on mobile and desktop.",
        "event_description_ar": "موعد تجريبي: قارن تنسيق الصفحة الرئيسية على الهاتف والحاسوب.",
        "event_offset": 4,
        "event_kind": "assignment",
    },
    {
        "code": "NET203",
        "title": "Computer Networks",
        "title_ar": "شبكات الحاسوب",
        "lecture_title": "Sample network fundamentals",
        "lecture": (
            "A computer network connects devices so that they can exchange data. "
            "An IP address identifies a network interface for routing packets. TCP provides reliable ordered delivery of a byte stream. "
            "UDP provides datagrams without guaranteeing delivery or ordering. DNS resolves domain names to information such as IP addresses. "
            "A switch forwards frames within a local network based on MAC addresses. "
            "A router forwards packets between different IP networks. HTTPS uses TLS to protect HTTP communication in transit. "
            "\n\nتربط شبكة الحاسوب الأجهزة لكي تتبادل البيانات. يحدد عنوان IP واجهة الشبكة لتوجيه الحزم. "
            "يوفر TCP نقل البيانات بصورة موثوقة ومرتبة، أما UDP فلا يضمن وصولها أو ترتيبها. "
            "يحل DNS أسماء النطاقات إلى عناوين IP وغيرها من المعلومات. "
            "يوجه المبدل الإطارات داخل الشبكة المحلية بينما يربط الموجه بين شبكات مختلفة. "
            "يحمي HTTPS الاتصال أثناء النقل باستخدام TLS."
        ),
        "assignment_title": "Sample network concepts exercise",
        "assignment": (
            "Practice exercise: explain the steps from entering a website address to loading a page. "
            "Discuss DNS, transport protocols and encrypted communication in your own words. "
            "تمرين تدريبي: اشرح مراحل فتح موقع ويب، ووضح دور DNS وبروتوكولات النقل والاتصال المشفر بكلماتك."
        ),
        "notice_title": "Networking revision topics",
        "notice_title_ar": "مواضيع مراجعة الشبكات",
        "notice_body": "Sample announcement: revise DNS, TCP and UDP, and explain the difference between switches and routers.",
        "notice_body_ar": "إعلان تجريبي: راجع DNS وTCP وUDP، واشرح الفرق بين المبدلات والموجهات.",
        "event_title": "Network concepts review",
        "event_title_ar": "مراجعة مفاهيم الشبكات",
        "event_description": "Sample review session covering DNS, protocols and local networks.",
        "event_description_ar": "جلسة مراجعة تجريبية تتناول DNS والبروتوكولات والشبكات المحلية.",
        "event_offset": 5,
        "event_kind": "lecture",
    },
    {
        "code": "DS204",
        "title": "Data Structures",
        "title_ar": "هياكل البيانات",
        "lecture_title": "Sample data structures fundamentals",
        "lecture": (
            "An array stores elements in an indexed sequence. A linked list stores nodes connected by references. "
            "A stack follows a last-in first-out order. A queue follows a first-in first-out order. "
            "A hash table uses a hash function to map keys to storage positions. "
            "A binary tree contains nodes with at most two children. Binary search repeatedly halves a sorted search range. "
            "Time complexity describes how running time grows with input size. "
            "\n\nتخزن المصفوفة العناصر على شكل تسلسل ذي فهارس. وتربط القائمة المرتبطة العقد بواسطة مراجع. "
            "يعمل المكدس وفق ترتيب الداخل أخيراً يخرج أولاً، بينما يعمل الطابور وفق ترتيب الداخل أولاً يخرج أولاً. "
            "يستخدم جدول التجزئة دالة لتحديد موضع تخزين المفتاح. "
            "تتكون الشجرة الثنائية من عقد لها ابنان على الأكثر. يقسم البحث الثنائي مجال البحث المرتب إلى نصفين في كل خطوة. "
            "يصف التعقيد الزمني نمو وقت التنفيذ مع زيادة حجم المدخلات."
        ),
        "assignment_title": "Sample data structures exercise",
        "assignment": (
            "Practice exercise: choose appropriate data structures for an undo feature and a waiting list. "
            "Explain the ordering rules and compare likely operation costs. "
            "تمرين تدريبي: اختر هياكل بيانات لخاصية التراجع وقائمة الانتظار، واشرح قواعد الترتيب وتكلفة العمليات."
        ),
        "notice_title": "Stacks and queues practice",
        "notice_title_ar": "التدريب على المكدسات والطوابير",
        "notice_body": "Sample announcement: review stack and queue ordering rules before trying the practice questions.",
        "notice_body_ar": "إعلان تجريبي: راجع قواعد ترتيب المكدسات والطوابير قبل تجربة أسئلة التدريب.",
        "event_title": "Data structures self-check",
        "event_title_ar": "اختبار ذاتي لهياكل البيانات",
        "event_description": "Sample quiz day covering arrays, linked lists, stacks and queues.",
        "event_description_ar": "يوم اختبار تجريبي يتناول المصفوفات والقوائم المرتبطة والمكدسات والطوابير.",
        "event_offset": 3,
        "event_kind": "quiz",
    },
)

SE_CAMPUS = {
    "code": "SE101",
    "title": "Software Engineering",
    "title_ar": "هندسة البرمجيات",
    "notice_title": "Welcome to Software Engineering",
    "notice_title_ar": "مرحباً بكم في هندسة البرمجيات",
    "notice_body": "Sample announcement: review the approved lecture and the assignment instructions in your course.",
    "notice_body_ar": "إعلان تجريبي: راجع المحاضرة المعتمدة وتعليمات الواجب في المقرر.",
    "event_title": "Software Engineering review",
    "event_title_ar": "مراجعة هندسة البرمجيات",
    "event_description": "Sample review session on requirements, design patterns and software testing.",
    "event_description_ar": "جلسة مراجعة تجريبية حول المتطلبات وأنماط التصميم واختبار البرمجيات.",
    "event_offset": 1,
    "event_kind": "lecture",
}

INSTRUCTOR_ONLY_COURSES = (
    {
        "code": "ARCH301",
        "title": "Software Architecture",
        "title_ar": "معمارية البرمجيات",
        "lecture_title": "Sample software architecture fundamentals",
        "lecture": (
            "Software architecture describes the major components of a system and their relationships. "
            "Layered architecture separates responsibilities into layers. A component exposes a defined interface. "
            "Coupling describes how strongly components depend on one another. Cohesion describes how closely a component's responsibilities relate. "
            "Architecture decisions balance quality attributes such as performance, reliability and modifiability. "
            "تصف معمارية البرمجيات مكونات النظام الرئيسية والعلاقات بينها. "
            "تفصل المعمارية الطبقية المسؤوليات، وتحدد الواجهات طريقة تفاعل المكونات. "
            "توازن القرارات المعمارية بين خصائص الجودة مثل الأداء والموثوقية وقابلية التعديل."
        ),
        "assignment_title": "Sample architecture evaluation exercise",
        "assignment": (
            "Practice exercise: compare a layered and modular architecture for a small application, using quality attributes. "
            "تمرين تدريبي: قارن بين معمارية طبقية ومعمارية معيارية لتطبيق صغير باستخدام خصائص الجودة."
        ),
        "notice_title": "Architecture review preparation",
        "notice_title_ar": "التحضير لمراجعة المعمارية",
        "notice_body": "Sample announcement: review architectural components, interfaces and quality attributes.",
        "notice_body_ar": "إعلان تجريبي: راجع المكونات المعمارية والواجهات وخصائص الجودة.",
        "event_title": "Architecture design review",
        "event_title_ar": "مراجعة تصميم المعمارية",
        "event_description": "Sample workshop on architecture patterns and quality trade-offs.",
        "event_description_ar": "ورشة تجريبية حول الأنماط المعمارية وموازنة خصائص الجودة.",
        "event_offset": 2,
        "event_kind": "lecture",
    },
    {
        "code": "QA302",
        "title": "Software Quality Assurance",
        "title_ar": "ضمان جودة البرمجيات",
        "lecture_title": "Sample software quality fundamentals",
        "lecture": (
            "Quality assurance uses planned activities to improve confidence in software quality. "
            "Verification checks whether a product conforms to specified requirements. "
            "Validation evaluates whether the product satisfies intended users' needs. "
            "A test case specifies inputs, execution conditions and expected results. "
            "Regression testing checks that a change has not broken existing behavior. "
            "ضمان الجودة هو مجموعة أنشطة مخططة لزيادة الثقة بجودة البرمجيات. "
            "يتحقق التثبت من مطابقة المنتج للمتطلبات، ويقيّم التحقق ملاءمته لاحتياجات المستخدمين. "
            "تحدد حالة الاختبار المدخلات والظروف والنتائج المتوقعة."
        ),
        "assignment_title": "Sample test planning exercise",
        "assignment": (
            "Practice exercise: identify quality risks in a student portal and draft a test plan covering those risks. "
            "تمرين تدريبي: حدد مخاطر الجودة في بوابة طلابية واقترح خطة اختبار تغطي تلك المخاطر."
        ),
        "notice_title": "Test planning practice",
        "notice_title_ar": "التدريب على تخطيط الاختبارات",
        "notice_body": "Sample announcement: review verification, validation and regression testing.",
        "notice_body_ar": "إعلان تجريبي: راجع التثبت والتحقق واختبار الانحدار.",
        "event_title": "Quality assurance review",
        "event_title_ar": "مراجعة ضمان الجودة",
        "event_description": "Sample review session on test plans and software quality.",
        "event_description_ar": "جلسة مراجعة تجريبية حول خطط الاختبار وجودة البرمجيات.",
        "event_offset": 4,
        "event_kind": "quiz",
    },
)

# First names chosen for the two shared demonstration accounts.
DEMO_ACCOUNT_NAMES = {
    ("student@example.test", "student"): ("Deema", "ديما", "Demo Student"),
    ("instructor@example.test", "instructor"): ("Dr. Hassan", "د. حسن", "Demo Instructor"),
}


def demo_account_name_ar(user):
    entry = DEMO_ACCOUNT_NAMES.get((user.email, user.role))
    return entry[1] if entry and user.name == entry[0] else None


# These are explicitly fictional display profiles, not university contacts or office hours.
DEMO_INSTRUCTOR_PROFILES = {
    "primary": {
        "display_name": "Dr. Hassan", "display_name_ar": "د. حسن",
        "office_hours": "Sun & Tue, 10:00–11:00", "office_hours_ar": "الأحد والثلاثاء، 10:00–11:00",
        "office_location": "Demo office A", "office_location_ar": "المكتب التجريبي أ",
    },
    "web": {
        "display_name": "Dr. Layan", "display_name_ar": "د. ليان",
        "office_hours": "Mon & Wed, 12:00–13:00", "office_hours_ar": "الاثنين والأربعاء، 12:00–13:00",
        "office_location": "Demo office B", "office_location_ar": "المكتب التجريبي ب",
    },
    "net": {
        "display_name": "Dr. Nabil", "display_name_ar": "د. نبيل",
        "office_hours": "Sun & Thu, 11:00–12:00", "office_hours_ar": "الأحد والخميس، 11:00–12:00",
        "office_location": "Demo office C", "office_location_ar": "المكتب التجريبي ج",
    },
}

DEMO_COURSE_INSTRUCTORS = {
    "SE101": "primary", "DB201": "primary", "WEB202": "web", "DS204": "web", "NET203": "net",
    "ARCH301": "primary", "QA302": "primary",
}

_ARABIC_TITLES = {
    (x["code"], x["title"]): x["title_ar"] for x in (SE_CAMPUS, *SAMPLE_COURSES, *INSTRUCTOR_ONLY_COURSES)
}


def arabic_course_title(course):
    """Offer a translation only for the known original sample titles."""
    return _ARABIC_TITLES.get((course.code, course.title))


# Extra examples are explicitly illustrative, not university-authored notices.
EXTRA_DEMO_NOTICES = (
    ("SE101", "New year break", "عطلة رأس السنة",
     "Sample notice: January 1 is marked as New Year's Day in the demonstration calendar. "
     "Refer to your university's official announcements for actual closure details.",
     "إعلان تجريبي: تم تحديد الأول من كانون الثاني كرأس السنة في التقويم التجريبي. "
     "يرجى مراجعة إعلانات الجامعة الرسمية للتأكد من مواعيد التعطيل الفعلية."),
    ("DB201", "SQL practice reminder", "تذكير بتدريب SQL",
     "Sample reminder: practice SELECT statements and joins before the next database review.",
     "تذكير تجريبي: تدرّب على عبارات SELECT وربط الجداول قبل مراجعة قواعد البيانات القادمة."),
    ("WEB202", "Coursework checklist", "قائمة مراجعة الواجب",
     "Sample reminder: check keyboard navigation, form labels and mobile layout before reviewing your web exercise.",
     "تذكير تجريبي: تحقق من التنقل بلوحة المفاتيح وتسميات الحقول وتنسيق الهاتف قبل مراجعة تمرين الويب."),
)

# Fixed dates are intentional for this year-end demonstration; startup never shifts them.
EXTRA_DEMO_EVENTS = (
    ("SE101", "New Year's Day holiday", "عطلة رأس السنة",
     "New Year's Day, 1 January 2027. Sample calendar entry; not a verified university closure.",
     "رأس السنة في 1 كانون الثاني 2027. موعد في التقويم التجريبي، وليس تأكيداً لتعطيل الجامعة.",
     (2027, 1, 1), "holiday"),
    ("WEB202", "Web revision workshop", "ورشة مراجعة تطوير الويب",
     "Sample revision workshop: responsive design and accessibility.",
     "ورشة مراجعة تجريبية حول التصميم المتجاوب وإمكانية الوصول.",
     (2027, 1, 4), "lecture"),
)

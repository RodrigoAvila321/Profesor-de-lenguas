"""Hand-written course content for the Mandarin Chinese route (explanations in Spanish).

`build_zh_data.py` combines this with the open data sets and writes
src/profesor/content/zh/course.json.
"""

TONES = [
    {
        "tone": 1, "mark": "ā", "name": "Primer tono", "shape": "alto y sostenido",
        "tip": "Como cantar una nota larga y aguda sin cambiarla. Es el tono de «mamá» en chino.",
        "example": "妈", "pinyin": "mā", "meaning": "mamá",
    },
    {
        "tone": 2, "mark": "á", "name": "Segundo tono", "shape": "sube",
        "tip": "Sube de medio a alto, como cuando preguntas sorprendido «¿sí?».",
        "example": "麻", "pinyin": "má", "meaning": "cáñamo",
    },
    {
        "tone": 3, "mark": "ǎ", "name": "Tercer tono", "shape": "baja y vuelve a subir",
        "tip": "Baja hasta lo más grave y vuelve a subir. En una frase normal casi solo se oye la parte baja.",
        "example": "马", "pinyin": "mǎ", "meaning": "caballo",
    },
    {
        "tone": 4, "mark": "à", "name": "Cuarto tono", "shape": "baja fuerte",
        "tip": "Cae rápido de alto a bajo, como una orden seca: «¡No!».",
        "example": "骂", "pinyin": "mà", "meaning": "regañar",
    },
    {
        "tone": 0, "mark": "a", "name": "Tono neutro", "shape": "corto y suave",
        "tip": "Sílaba breve y relajada, sin marca. Aparece en partículas y en la segunda sílaba de muchas palabras.",
        "example": "吗", "pinyin": "ma", "meaning": "partícula de pregunta",
    },
]

INITIALS = [
    {"p": "b", "tip": "Como una «p» suave, sin soltar aire.", "ex": "八", "py": "bā"},
    {"p": "p", "tip": "«p» con un soplo de aire fuerte.", "ex": "跑", "py": "pǎo"},
    {"p": "m", "tip": "Igual que en español.", "ex": "妈", "py": "mā"},
    {"p": "f", "tip": "Igual que en español.", "ex": "飞", "py": "fēi"},
    {"p": "d", "tip": "Como una «t» suave, sin aire.", "ex": "大", "py": "dà"},
    {"p": "t", "tip": "«t» con un soplo de aire.", "ex": "他", "py": "tā"},
    {"p": "n", "tip": "Igual que en español.", "ex": "你", "py": "nǐ"},
    {"p": "l", "tip": "Igual que en español.", "ex": "来", "py": "lái"},
    {"p": "g", "tip": "Como una «k» suave, sin aire (no como la «g» de «gente»).", "ex": "哥", "py": "gē"},
    {"p": "k", "tip": "«k» con un soplo de aire.", "ex": "看", "py": "kàn"},
    {"p": "h", "tip": "Como la «j» española, pero más suave.", "ex": "好", "py": "hǎo"},
    {"p": "j", "tip": "Como una «ch» suave con la punta de la lengua abajo, sin aire.", "ex": "九", "py": "jiǔ"},
    {"p": "q", "tip": "Como «ch» con soplo de aire y labios en sonrisa.", "ex": "七", "py": "qī"},
    {"p": "x", "tip": "Entre «s» y «sh», con la lengua abajo y labios en sonrisa.", "ex": "小", "py": "xiǎo"},
    {"p": "zh", "tip": "«ch» con la punta de la lengua doblada hacia atrás, sin aire.", "ex": "中", "py": "zhōng"},
    {"p": "ch", "tip": "Como «zh», pero soltando aire.", "ex": "吃", "py": "chī"},
    {"p": "sh", "tip": "«sh» inglesa con la lengua doblada hacia atrás.", "ex": "是", "py": "shì"},
    {"p": "r", "tip": "Parecida a la «r» inglesa de «red», con la lengua hacia atrás; nunca vibra.", "ex": "人", "py": "rén"},
    {"p": "z", "tip": "Como «ds» en «adsorber», sin aire.", "ex": "字", "py": "zì"},
    {"p": "c", "tip": "Como «ts» con un soplo de aire.", "ex": "菜", "py": "cài"},
    {"p": "s", "tip": "Igual que la «s» española.", "ex": "四", "py": "sì"},
    {"p": "y", "tip": "Como la «i» española al inicio de sílaba.", "ex": "一", "py": "yī"},
    {"p": "w", "tip": "Como la «u» española al inicio de sílaba («hue»).", "ex": "五", "py": "wǔ"},
]

FINALS = [
    {"p": "a", "tip": "Como la «a» española.", "ex": "八", "py": "bā"},
    {"p": "o", "tip": "Como «uo» rápido.", "ex": "我", "py": "wǒ"},
    {"p": "e", "tip": "Sonido de garganta, entre «e» y «a», con la boca relajada (como la «e» del inglés «the»).", "ex": "喝", "py": "hē"},
    {"p": "i", "tip": "Como la «i». Después de z, c, s, zh, ch, sh y r se vuelve un zumbido sin vocal clara.", "ex": "你", "py": "nǐ"},
    {"p": "u", "tip": "Como la «u» española.", "ex": "五", "py": "wǔ"},
    {"p": "ü", "tip": "Di «i» con los labios redondeados como para «u» (la «u» francesa). Tras j, q, x, y se escribe «u».", "ex": "女", "py": "nǚ"},
    {"p": "ai", "tip": "Como «ai» en «aire».", "ex": "爱", "py": "ài"},
    {"p": "ei", "tip": "Como «ei» en «rey».", "ex": "北", "py": "běi"},
    {"p": "ao", "tip": "Como «au» en «aula».", "ex": "好", "py": "hǎo"},
    {"p": "ou", "tip": "Como «ou» con la o cerrada.", "ex": "手", "py": "shǒu"},
    {"p": "an", "tip": "«an» con la n en la punta de la lengua.", "ex": "饭", "py": "fàn"},
    {"p": "en", "tip": "«en» con la e relajada (casi «an» corto).", "ex": "门", "py": "mén"},
    {"p": "ang", "tip": "«an» nasal, terminando en la garganta como en el inglés «song».", "ex": "忙", "py": "máng"},
    {"p": "eng", "tip": "Como «ang», pero con la e relajada.", "ex": "冷", "py": "lěng"},
    {"p": "ong", "tip": "«ung» nasal, con la boca redondeada.", "ex": "东", "py": "dōng"},
    {"p": "er", "tip": "Vocal relajada terminada con la lengua doblada hacia atrás, como «ar» en inglés americano.", "ex": "二", "py": "èr"},
    {"p": "ie", "tip": "Como «ie» en «pie».", "ex": "写", "py": "xiě"},
    {"p": "iu", "tip": "Abreviatura de «iou»: suena «iou».", "ex": "六", "py": "liù"},
    {"p": "ian", "tip": "Se pronuncia «ien», no «ian».", "ex": "天", "py": "tiān"},
    {"p": "in / ing", "tip": "«in» corto; «ing» nasal en la garganta.", "ex": "请", "py": "qǐng"},
    {"p": "ui", "tip": "Abreviatura de «uei»: suena «uei».", "ex": "水", "py": "shuǐ"},
    {"p": "un", "tip": "Abreviatura de «uen»; tras j, q, x es «ün».", "ex": "准", "py": "zhǔn"},
    {"p": "üe", "tip": "«ü» seguida de «e»; tras j, q, x se escribe «ue».", "ex": "学", "py": "xué"},
]

TONE_RULES = [
    {
        "title": "Dos terceros tonos seguidos",
        "rule": "Si dos sílabas de tercer tono van juntas, la primera se pronuncia en segundo tono. Se sigue escribiendo con la marca original.",
        "example": "你好", "written": "nǐ hǎo", "said": "ní hǎo", "meaning": "hola",
    },
    {
        "title": "不 (bù) antes de cuarto tono",
        "rule": "不 se pronuncia bú (segundo tono) cuando la sílaba siguiente es de cuarto tono.",
        "example": "不是", "written": "bù shì", "said": "bú shì", "meaning": "no es",
    },
    {
        "title": "一 (yī) cambia según lo que sigue",
        "rule": "Antes de cuarto tono se dice yí; antes de los tonos 1, 2 y 3 se dice yì. Al contar o al final de la palabra se mantiene yī.",
        "example": "一个", "written": "yī gè", "said": "yí ge", "meaning": "uno (con clasificador)",
    },
    {
        "title": "¿Dónde va la marca del tono?",
        "rule": "Sobre la «a» o la «e» si aparecen; en «ou», sobre la «o»; en los demás casos, sobre la última vocal (guǐ, liù).",
        "example": "好", "written": "hǎo", "said": "hǎo", "meaning": "bueno",
    },
]

# Syllable sets for "¿Qué tono escuchaste?" (one character per tone 1-4).
TONE_DRILLS = [
    {"syllable": "ma", "chars": ["妈", "麻", "马", "骂"]},
    {"syllable": "ba", "chars": ["八", "拔", "把", "爸"]},
    {"syllable": "yi", "chars": ["衣", "姨", "椅", "意"]},
    {"syllable": "wu", "chars": ["屋", "无", "五", "雾"]},
    {"syllable": "tang", "chars": ["汤", "糖", "躺", "烫"]},
    {"syllable": "shi", "chars": ["诗", "十", "使", "是"]},
    {"syllable": "fei", "chars": ["飞", "肥", "匪", "费"]},
    {"syllable": "tu", "chars": ["秃", "图", "土", "兔"]},
    {"syllable": "ji", "chars": ["鸡", "急", "几", "记"]},
    {"syllable": "xi", "chars": ["西", "习", "洗", "戏"]},
    {"syllable": "you", "chars": ["优", "油", "有", "又"]},
    {"syllable": "shu", "chars": ["书", "熟", "鼠", "树"]},
    {"syllable": "mai", "chars": [None, "埋", "买", "卖"]},
    {"syllable": "tian", "chars": ["天", "田", "舔", None]},
    {"syllable": "hao", "chars": [None, "毫", "好", "号"]},
]
TONE_DRILL_PINYIN = {
    "ma": ["mā", "má", "mǎ", "mà"], "ba": ["bā", "bá", "bǎ", "bà"], "yi": ["yī", "yí", "yǐ", "yì"],
    "wu": ["wū", "wú", "wǔ", "wù"], "tang": ["tāng", "táng", "tǎng", "tàng"], "shi": ["shī", "shí", "shǐ", "shì"],
    "fei": ["fēi", "féi", "fěi", "fèi"], "tu": ["tū", "tú", "tǔ", "tù"], "ji": ["jī", "jí", "jǐ", "jì"],
    "xi": ["xī", "xí", "xǐ", "xì"], "you": ["yōu", "yóu", "yǒu", "yòu"], "shu": ["shū", "shú", "shǔ", "shù"],
    "mai": ["māi", "mái", "mǎi", "mài"], "tian": ["tiān", "tián", "tiǎn", "tiàn"], "hao": ["hāo", "háo", "hǎo", "hào"],
}

# The eight basic strokes, each shown inside a real character (stroke index is 0-based).
STROKES = [
    {"name": "横", "pinyin": "héng", "es": "Horizontal", "how": "De izquierda a derecha, recto y con una ligera subida.", "char": "一", "index": 0},
    {"name": "竖", "pinyin": "shù", "es": "Vertical", "how": "De arriba hacia abajo, recto.", "char": "十", "index": 1},
    {"name": "撇", "pinyin": "piě", "es": "Diagonal a la izquierda", "how": "Baja curvándose hacia la izquierda y termina fino.", "char": "人", "index": 0},
    {"name": "捺", "pinyin": "nà", "es": "Diagonal a la derecha", "how": "Baja hacia la derecha y se ensancha al final.", "char": "人", "index": 1},
    {"name": "点", "pinyin": "diǎn", "es": "Punto", "how": "Trazo corto inclinado hacia abajo a la derecha.", "char": "六", "index": 0},
    {"name": "提", "pinyin": "tí", "es": "Subida", "how": "Trazo corto que sube rápido hacia la derecha.", "char": "汉", "index": 2},
    {"name": "折", "pinyin": "zhé", "es": "Quiebre", "how": "Cambia de dirección en ángulo sin levantar el lápiz.", "char": "口", "index": 1},
    {"name": "钩", "pinyin": "gōu", "es": "Gancho", "how": "Al final del trazo se hace un pequeño gancho.", "char": "小", "index": 0},
]

STROKE_RULES = [
    {"rule": "先横后竖", "es": "Primero la horizontal, luego la vertical", "char": "十", "detail": "Cuando una horizontal y una vertical se cruzan, va primero la horizontal."},
    {"rule": "先撇后捺", "es": "Primero la diagonal izquierda, luego la derecha", "char": "八", "detail": "El trazo que baja a la izquierda va antes que el que baja a la derecha."},
    {"rule": "从上到下", "es": "De arriba hacia abajo", "char": "三", "detail": "Los trazos y componentes de arriba se escriben primero."},
    {"rule": "从左到右", "es": "De izquierda a derecha", "char": "好", "detail": "Primero el componente de la izquierda (女) y luego el de la derecha (子)."},
    {"rule": "从外到内", "es": "De afuera hacia adentro", "char": "月", "detail": "Primero el marco exterior y luego lo de adentro."},
    {"rule": "先里头后封口", "es": "Primero lo de adentro, luego se cierra", "char": "回", "detail": "En un recinto cerrado, el trazo inferior que cierra la caja va al final."},
    {"rule": "先中间后两边", "es": "Primero el centro, luego los lados", "char": "小", "detail": "Si hay un trazo central con otros simétricos, el central va primero."},
]

# Frequent components (radicals) with a short memory hook.
RADICALS = [
    {"r": "亻", "full": "人", "pinyin": "rén", "es": "persona", "hint": "Una persona de pie vista de lado. Cuando va a la izquierda de un carácter se estrecha así."},
    {"r": "口", "full": "口", "pinyin": "kǒu", "es": "boca", "hint": "Una boca abierta. Aparece en acciones de la boca (comer, beber, llamar) y en partículas habladas."},
    {"r": "氵", "full": "水", "pinyin": "shuǐ", "es": "agua", "hint": "Tres gotas de agua: líquidos, lavar, ríos."},
    {"r": "扌", "full": "手", "pinyin": "shǒu", "es": "mano", "hint": "Una mano con sus dedos: acciones que se hacen con las manos."},
    {"r": "讠", "full": "言", "pinyin": "yán", "es": "palabra, hablar", "hint": "Forma simplificada de 言 (palabras que salen de la boca): hablar, leer, preguntar."},
    {"r": "女", "full": "女", "pinyin": "nǚ", "es": "mujer", "hint": "Una mujer arrodillada con los brazos cruzados: parentesco femenino."},
    {"r": "木", "full": "木", "pinyin": "mù", "es": "árbol, madera", "hint": "Un árbol con tronco, ramas y raíces: objetos de madera."},
    {"r": "日", "full": "日", "pinyin": "rì", "es": "sol, día", "hint": "El sol dibujado cuadrado con un punto al centro: tiempo y luz."},
    {"r": "月", "full": "月", "pinyin": "yuè", "es": "luna; carne", "hint": "Una media luna. A la izquierda suele indicar partes del cuerpo (viene de 肉, carne)."},
    {"r": "艹", "full": "草", "pinyin": "cǎo", "es": "hierba, planta", "hint": "Dos brotes de hierba encima del carácter: plantas, verduras, flores."},
    {"r": "宀", "full": "宀", "pinyin": "mián", "es": "techo", "hint": "Un techo con chimenea: casas y lo que hay bajo techo."},
    {"r": "辶", "full": "辶", "pinyin": "chuò", "es": "caminar, avanzar", "hint": "Un camino con pasos que se escribe al final por debajo: movimiento y distancia."},
    {"r": "忄", "full": "心", "pinyin": "xīn", "es": "corazón, sentimiento", "hint": "El corazón (心) escrito de pie a la izquierda: emociones y estados de ánimo."},
    {"r": "心", "full": "心", "pinyin": "xīn", "es": "corazón, mente", "hint": "Un corazón con sus cavidades; abajo del carácter indica pensar o sentir."},
    {"r": "纟", "full": "糸", "pinyin": "sī", "es": "seda, hilo", "hint": "Un hilo de seda enrollado: hilos, unir, tejer."},
    {"r": "饣", "full": "食", "pinyin": "shí", "es": "comida", "hint": "Forma simplificada de 食 (comida): comer, platos, restaurantes."},
    {"r": "钅", "full": "金", "pinyin": "jīn", "es": "metal, oro", "hint": "Forma simplificada de 金: metales y dinero."},
    {"r": "土", "full": "土", "pinyin": "tǔ", "es": "tierra", "hint": "Un brote que sale del suelo: tierra, lugares."},
    {"r": "门", "full": "门", "pinyin": "mén", "es": "puerta", "hint": "Una puerta de dos hojas vista de frente."},
    {"r": "囗", "full": "囗", "pinyin": "wéi", "es": "recinto, cerca", "hint": "Un cerco que encierra algo: país, volver, imagen."},
    {"r": "贝", "full": "贝", "pinyin": "bèi", "es": "concha; dinero", "hint": "Una concha: en la antigüedad se usaba como moneda, por eso indica valor."},
    {"r": "车", "full": "车", "pinyin": "chē", "es": "vehículo", "hint": "Un carro visto desde arriba: el eje y las ruedas."},
    {"r": "目", "full": "目", "pinyin": "mù", "es": "ojo", "hint": "Un ojo dibujado en vertical: mirar, dormir."},
    {"r": "页", "full": "页", "pinyin": "yè", "es": "cabeza; página", "hint": "Originalmente una cabeza sobre un cuerpo; hoy también significa página."},
    {"r": "⻊", "full": "足", "match": ["足"], "pinyin": "zú", "es": "pie", "hint": "El pie (足) escrito a la izquierda: correr, seguir, camino."},
    {"r": "走", "full": "走", "pinyin": "zǒu", "es": "caminar", "hint": "Una persona dando pasos: levantarse, irse."},
    {"r": "王", "full": "玉", "pinyin": "yù", "es": "jade", "hint": "Como componente a la izquierda representa el jade (玉): objetos valiosos y redondos."},
    {"r": "灬", "full": "火", "pinyin": "huǒ", "es": "fuego", "hint": "El fuego (火) escrito como cuatro puntos en la parte de abajo: calor, cocinar."},
    {"r": "火", "full": "火", "pinyin": "huǒ", "es": "fuego", "hint": "Una fogata con chispas a los lados."},
    {"r": "子", "full": "子", "pinyin": "zǐ", "es": "niño", "hint": "Un bebé envuelto con los brazos abiertos."},
    {"r": "大", "full": "大", "pinyin": "dà", "es": "grande", "hint": "Una persona con brazos y piernas abiertos: algo grande."},
    {"r": "力", "full": "力", "pinyin": "lì", "es": "fuerza", "hint": "Un brazo haciendo fuerza: trabajo, movimiento."},
    {"r": "刂", "full": "刀", "pinyin": "dāo", "es": "cuchillo", "hint": "El cuchillo (刀) en vertical a la derecha: cortar, separar."},
    {"r": "又", "full": "又", "pinyin": "yòu", "es": "mano; otra vez", "hint": "Una mano derecha estilizada."},
    {"r": "见", "full": "见", "pinyin": "jiàn", "es": "ver", "hint": "Un ojo grande sobre unas piernas: alguien que mira."},
    {"r": "疒", "full": "疒", "pinyin": "nè", "es": "enfermedad", "hint": "Una cama inclinada donde descansa un enfermo."},
    {"r": "广", "full": "广", "pinyin": "guǎng", "es": "cobertizo, edificio", "hint": "Un techo abierto por un lado: tiendas, camas, edificios."},
    {"r": "阝", "full": "阜 / 邑", "pinyin": "fù", "es": "colina (izq.) / ciudad (der.)", "hint": "Parece una oreja: a la izquierda significa colina; a la derecha, ciudad."},
    {"r": "彳", "full": "彳", "pinyin": "chì", "es": "paso", "hint": "Dos personas caminando una detrás de otra: pasos y movimiento."},
    {"r": "攵", "full": "攴", "pinyin": "pū", "es": "golpear, acción", "hint": "Una mano con un palo: indica una acción (enseñar, poner)."},
    {"r": "禾", "full": "禾", "pinyin": "hé", "es": "cereal", "hint": "Una espiga madura que se inclina: cosechas y cereales."},
    {"r": "⺮", "full": "竹", "pinyin": "zhú", "es": "bambú", "hint": "Dos ramas de bambú encima del carácter: objetos de bambú, como pinceles o listas."},
    {"r": "雨", "full": "雨", "pinyin": "yǔ", "es": "lluvia", "hint": "Gotas que caen bajo el cielo."},
    {"r": "马", "full": "马", "pinyin": "mǎ", "es": "caballo", "hint": "Un caballo simplificado; como componente suele dar el sonido «ma»."},
    {"r": "冫", "full": "冰", "pinyin": "bīng", "es": "hielo", "hint": "Dos gotas congeladas: frío, hielo."},
    {"r": "夕", "full": "夕", "pinyin": "xī", "es": "atardecer", "hint": "Una luna que empieza a salir: la tarde, la noche."},
    {"r": "田", "full": "田", "pinyin": "tián", "es": "campo", "hint": "Un campo de cultivo dividido en parcelas."},
    {"r": "欠", "full": "欠", "pinyin": "qiàn", "es": "bostezo, aliento", "hint": "Una persona con la boca abierta: cantar, respirar."},
]

# Sentences for "Palabras y frases". Tokens are HSK 1 words separated by spaces;
# "word|pinyin" overrides the dictionary reading (tone changes, neutral tones).
SENTENCES = [
    ("你 好 ！", "Hola."),
    ("我 是 学生 。", "Soy estudiante."),
    ("他 是 我 的 老师 。", "Él es mi profesor."),
    ("你 叫 什么 名字 ？", "¿Cómo te llamas?"),
    ("认识 你 很 高兴 。", "Encantado de conocerte."),
    ("你 是 中国 人 吗 ？", "¿Eres chino?"),
    ("我 不|bú 是 中国 人 。", "No soy chino."),
    ("谢谢 ！ 不客气 。", "Gracias. — De nada."),
    ("对不起 。 没关系 。", "Perdón. — No hay problema."),
    ("你 家 有 几 口 人 ？", "¿Cuántas personas hay en tu familia?"),
    ("我 家 有 四 口 人 。", "En mi familia somos cuatro."),
    ("今天 星期 几 ？", "¿Qué día de la semana es hoy?"),
    ("现在 几 点 ？", "¿Qué hora es?"),
    ("现在 三 点 半 。", "Son las tres y media."),
    ("我 想 喝 茶 。", "Quiero tomar té."),
    ("你 喜欢 吃 什么 ？", "¿Qué te gusta comer?"),
    ("我 喜欢 吃 米饭 。", "Me gusta comer arroz."),
    ("这 是 什么 ？", "¿Qué es esto?"),
    ("这 是 我 的 书 。", "Este es mi libro."),
    ("多少 钱 ？", "¿Cuánto cuesta?"),
    ("太 贵 了 ！", "¡Es demasiado caro!"),
    ("洗手间 在 哪儿 ？", "¿Dónde está el baño?"),
    ("医院 在 学校 旁边 。", "El hospital está al lado de la escuela."),
    ("我 坐 飞机 去 北京 。", "Voy a Pekín en avión."),
    ("明天 见 ！", "¡Hasta mañana!"),
    ("他 在 学校 学习 汉语 。", "Él estudia chino en la escuela."),
    ("我 会 说 一点儿|yìdiǎnr 汉语 。", "Hablo un poco de chino."),
    ("你 明白 吗 ？", "¿Entiendes?"),
    ("请 再 说 一|yí 次 。", "Por favor, dilo otra vez."),
    ("今天 天气 很 好 。", "Hoy hace buen tiempo."),
    ("外边 下雨 了 。", "Afuera empezó a llover."),
    ("我 很 累 ， 想 休息 。", "Estoy muy cansado; quiero descansar."),
    ("我 早上 七 点 起床 。", "Me levanto a las siete de la mañana."),
    ("我们 一起|yìqǐ 去 吃饭 吧 ！", "¡Vamos a comer juntos!"),
    ("他 正在 打电话 。", "Él está hablando por teléfono."),
    ("我 的 手机 呢 ？", "¿Y mi celular? (¿Dónde está?)"),
    ("你 去 过|guo 中国 吗 ？", "¿Has estado en China?"),
    ("我 女儿 今年 六 岁 。", "Mi hija tiene seis años."),
    ("我 的 朋友 是 医生 。", "Mi amigo es médico."),
    ("我们 下午 开会 。", "Tenemos reunión en la tarde."),
    ("请问 ， 火车 站 在 哪里 ？", "Disculpe, ¿dónde está la estación de tren?"),
    ("我 不 知道 。", "No lo sé."),
    ("他 比 我 高 。", "Él es más alto que yo."),
    ("你 想 喝 什么 ？", "¿Qué quieres beber?"),
    ("我 要 一|yì 杯 茶 。", "Quiero una taza de té."),
    ("她 是 我 姐姐 。", "Ella es mi hermana mayor."),
    ("我 没有 钱 。", "No tengo dinero."),
    ("这 个|ge 菜 很 好吃 。", "Este plato está muy rico."),
    ("你 在 哪儿 工作 ？", "¿Dónde trabajas?"),
    ("我们 是 好 朋友 。", "Somos buenos amigos."),
]

# Characters taught first, in this order (numbers, people, basics). The rest follow
# by number of strokes and how many HSK 1 words use them.
FIRST_CHARS = (
    "一二三十八七"
    "四五六九人大"
    "小口日月中山"
    "我你他她好是"
    "不有在的了吗"
    "水火手女子门"
    "上下天年多少"
    "生学老师吃喝"
)

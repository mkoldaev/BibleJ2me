#!/usr/bin/env python3
"""
Генерирует config/ui_strings.json — локализованные короткие UI-строки J2ME
для всех 110 языков (опираясь на корректные переводы, исправляя машинные ошибки).
"""
from __future__ import annotations

import json
from pathlib import Path

# Базовые английские строки (fallback для редких ключей)
DEFAULT_UI = {
    "ot": "Old Testament",
    "nt": "New Testament",
    "select": "OK",
    "back": "Back",
    "exit": "Exit",
    "next": "Next",
    "prev": "Prev",
    "continue": "Continue",
    "bookmarks": "Bookmarks",
    "add_bm": "Bookmark",
    "font": "Font",
    "delete": "Delete",
    "about": "About",
    "font_s": "S",
    "font_m": "M",
    "font_l": "L",
    "saved": "Saved",
    "empty": "Empty",
    "menu": "Menu",
    "books": "Books",
}

# Полные и проверенные переводы UI на 110 языков
# (ключи не указанные явно наследуют DEFAULT_UI)
LANG_UI: dict[str, dict[str, str]] = {
    "en": {},
    "ru": {
        "ot": "Ветхий Завет", "nt": "Новый Завет", "select": "Выбор", "back": "Назад",
        "exit": "Выход", "next": "След.", "prev": "Пред.", "continue": "Продолжить",
        "bookmarks": "Закладки", "add_bm": "В закладки", "font": "Шрифт", "delete": "Удалить",
        "about": "О переводе", "font_s": "Мал.", "font_m": "Сред.", "font_l": "Круп.",
        "saved": "Сохранено", "empty": "Пусто", "menu": "Меню", "books": "Книги",
    },
    "uk": {
        "ot": "Старий Завіт", "nt": "Новий Завіт", "select": "Вибір", "back": "Назад",
        "exit": "Вихід", "next": "Далі", "prev": "Попер.", "continue": "Продовжити",
        "bookmarks": "Закладки", "add_bm": "В закладки", "font": "Шрифт", "delete": "Видалити",
        "about": "Про переклад", "font_s": "Мал.", "font_m": "Серед.", "font_l": "Вел.",
        "saved": "Збережено", "empty": "Порожньо", "menu": "Меню", "books": "Книги",
    },
    "be": {
        "ot": "Стары Запавет", "nt": "Новы Запавет", "select": "Выбар", "back": "Назад",
        "exit": "Выхад", "next": "Далей", "prev": "Папяр.", "continue": "Працягнуць",
        "bookmarks": "Закладкі", "add_bm": "У закладкі", "font": "Шрыфт", "delete": "Выдаліць",
        "about": "Пра пераклад", "saved": "Захавана", "empty": "Пуста", "menu": "Меню", "books": "Кнігі",
    },
    "de": {
        "ot": "Altes Testament", "nt": "Neues Testament", "select": "Wählen", "back": "Zurück",
        "exit": "Beenden", "next": "Weiter", "prev": "Zurück", "continue": "Weiterlesen",
        "bookmarks": "Lesezeichen", "add_bm": "Merken", "font": "Schrift", "delete": "Löschen",
        "about": "Info", "font_s": "Klein", "font_m": "Mittel", "font_l": "Groß",
        "saved": "Gespeichert", "empty": "Leer", "menu": "Menü", "books": "Bücher",
    },
    "es": {
        "ot": "Antiguo Testamento", "nt": "Nuevo Testamento", "select": "Elegir", "back": "Atrás",
        "exit": "Salir", "next": "Siguiente", "prev": "Anterior", "continue": "Continuar",
        "bookmarks": "Marcadores", "add_bm": "Guardar", "font": "Fuente", "delete": "Borrar",
        "about": "Acerca de", "saved": "Guardado", "empty": "Vacío", "menu": "Menú", "books": "Libros",
    },
    "fr": {
        "ot": "Ancien Testament", "nt": "Nouveau Testament", "select": "Choisir", "back": "Retour",
        "exit": "Quitter", "next": "Suivant", "prev": "Précédent", "continue": "Continuer",
        "bookmarks": "Signets", "add_bm": "Marquer", "font": "Police", "delete": "Supprimer",
        "about": "À propos", "saved": "Enregistré", "empty": "Vide", "menu": "Menu", "books": "Livres",
    },
    "pt": {
        "ot": "Antigo Testamento", "nt": "Novo Testamento", "select": "Abrir", "back": "Voltar",
        "exit": "Sair", "next": "Próximo", "prev": "Anterior", "continue": "Continuar",
        "bookmarks": "Marcadores", "add_bm": "Marcar", "font": "Fonte", "delete": "Apagar",
        "about": "Sobre", "saved": "Salvo", "empty": "Vazio", "menu": "Menu", "books": "Livros",
    },
    "it": {
        "ot": "Antico Testamento", "nt": "Nuovo Testamento", "select": "Apri", "back": "Indietro",
        "exit": "Esci", "next": "Avanti", "prev": "Prec.", "continue": "Continua",
        "bookmarks": "Segnalibri", "add_bm": "Salva", "font": "Carattere", "delete": "Elimina",
        "about": "Info", "saved": "Salvato", "empty": "Vuoto", "menu": "Menu", "books": "Libri",
    },
    "pl": {
        "ot": "Stary Testament", "nt": "Nowy Testament", "select": "Wybierz", "back": "Wstecz",
        "exit": "Wyjście", "next": "Następny", "prev": "Poprzedni", "continue": "Kontynuuj",
        "bookmarks": "Zakładki", "add_bm": "Dodaj", "font": "Czcionka", "delete": "Usuń",
        "about": "O wydaniu", "saved": "Zapisano", "empty": "Pusto", "menu": "Menu", "books": "Księgi",
    },
    "cs": {
        "ot": "Starý zákon", "nt": "Nový zákon", "select": "Vybrat", "back": "Zpět",
        "exit": "Konec", "next": "Další", "prev": "Předch.", "continue": "Pokračovat",
        "bookmarks": "Záložky", "add_bm": "Uložit", "font": "Písmo", "delete": "Smazat",
        "about": "O překladu", "saved": "Uloženo", "empty": "Prázdné", "menu": "Menu", "books": "Knihy",
    },
    "sk": {
        "ot": "Starý zákon", "nt": "Nový zákon", "select": "Vybrať", "back": "Späť",
        "exit": "Koniec", "next": "Ďalšia", "prev": "Predch.", "continue": "Pokračovať",
        "bookmarks": "Záložky", "add_bm": "Uložiť", "font": "Písmo", "delete": "Zmazať",
        "about": "O preklade", "saved": "Uložené", "empty": "Prázdne", "menu": "Menu", "books": "Knihy",
    },
    "bg": {
        "ot": "Стар Завет", "nt": "Нов Завет", "select": "Избор", "back": "Назад",
        "exit": "Изход", "next": "Следв.", "prev": "Пред.", "continue": "Продължи",
        "bookmarks": "Отметки", "add_bm": "Отбележи", "font": "Шрифт", "delete": "Изтрий",
        "about": "Инфо", "saved": "Запазено", "empty": "Празно", "menu": "Меню", "books": "Книги",
    },
    "sr": {
        "ot": "Стари Завет", "nt": "Нови Завет", "select": "Изабери", "back": "Назад",
        "exit": "Излаз", "next": "След.", "prev": "Претх.", "continue": "Настави",
        "bookmarks": "Обележивачи", "add_bm": "Сачувај", "font": "Фонт", "delete": "Обриши",
        "about": "О преводу", "saved": "Сачувано", "empty": "Празно", "menu": "Мени", "books": "Књиге",
    },
    "hr": {
        "ot": "Stari zavjet", "nt": "Novi zavjet", "select": "Odaberi", "back": "Natrag",
        "exit": "Izlaz", "next": "Sljedeće", "prev": "Preth.", "continue": "Nastavi",
        "bookmarks": "Oznake", "add_bm": "Spremi", "font": "Font", "delete": "Obriši",
        "about": "O prijevodu", "saved": "Spremljeno", "empty": "Prazno", "menu": "Izbornik", "books": "Knjige",
    },
    "bs": {
        "ot": "Stari zavjet", "nt": "Novi zavjet", "select": "Odaberi", "back": "Nazad",
        "exit": "Izlaz", "next": "Sljedeće", "prev": "Preth.", "continue": "Nastavi",
        "bookmarks": "Oznake", "add_bm": "Sačuvaj", "font": "Font", "delete": "Obriši",
        "about": "O prijevodu", "books": "Knjige",
    },
    "mk": {
        "ot": "Стар Завет", "nt": "Нов Завет", "select": "Избери", "back": "Назад",
        "exit": "Излез", "next": "След.", "prev": "Претх.", "continue": "Продолжи",
        "bookmarks": "Обележувачи", "font": "Фонт", "delete": "Избриши", "books": "Книги",
    },
    "sl": {
        "ot": "Stara zaveza", "nt": "Nova zaveza", "select": "Izberi", "back": "Nazaj",
        "exit": "Izhod", "next": "Naprej", "prev": "Nazaj", "continue": "Nadaljuj",
        "bookmarks": "Zaznamki", "font": "Pisava", "delete": "Izbriši", "books": "Knjige",
    },
    "cu": {
        "ot": "Ветхїй Завѣтъ", "nt": "Новый Завѣтъ", "select": "Выборъ", "back": "Назадъ",
        "exit": "Исходъ", "next": "Далѣе", "prev": "Пред.", "continue": "Продолжити",
        "bookmarks": "Закладки", "font": "Шрифтъ", "books": "Книги",
    },
    "du": {
        "ot": "Oude Testament", "nt": "Nieuwe Testament", "select": "Kies", "back": "Terug",
        "exit": "Sluiten", "next": "Volgende", "prev": "Vorige", "continue": "Verder",
        "bookmarks": "Bladwijzers", "add_bm": "Bewaar", "font": "Letter", "delete": "Wissen",
        "about": "Info", "saved": "Opgeslagen", "empty": "Leeg", "menu": "Menu", "books": "Boeken",
    },
    "af": {
        "ot": "Ou Testament", "nt": "Nuwe Testament", "select": "Kies", "back": "Terug",
        "exit": "Verlaat", "next": "Volgende", "prev": "Vorige", "continue": "Gaan voort",
        "bookmarks": "Boekmerke", "font": "Lettertipe", "delete": "Verwyder", "books": "Boeke",
    },
    "da": {
        "ot": "Det Gamle Testamente", "nt": "Det Nye Testamente", "select": "Vælg", "back": "Tilbage",
        "exit": "Afslut", "next": "Næste", "prev": "Forrige", "continue": "Fortsæt",
        "bookmarks": "Bogmærker", "font": "Skrifttype", "delete": "Slet", "books": "Bøger",
    },
    "no": {
        "ot": "Det gamle testamente", "nt": "Det nye testamente", "select": "Velg", "back": "Tilbake",
        "exit": "Avslutt", "next": "Neste", "prev": "Forrige", "continue": "Fortsett",
        "bookmarks": "Bokmerker", "font": "Skrift", "delete": "Slett", "books": "Bøker",
    },
    "sv": {
        "ot": "Gamla testamentet", "nt": "Nya testamentet", "select": "Välj", "back": "Tillbaka",
        "exit": "Avsluta", "next": "Nästa", "prev": "Föreg.", "continue": "Fortsätt",
        "bookmarks": "Bokmärken", "font": "Textstorlek", "delete": "Ta bort", "books": "Böcker",
    },
    "is": {
        "ot": "Gamla testamentið", "nt": "Nýja testamentið", "select": "Velja", "back": "Til baka",
        "exit": "Hætta", "next": "Næsta", "prev": "Fyrri", "continue": "Halda áfram",
        "bookmarks": "Bókamerki", "font": "Letur", "delete": "Eyða", "books": "Bækur",
    },
    "fi": {
        "ot": "Vanha testamentti", "nt": "Uusi testamentti", "select": "Valitse", "back": "Takaisin",
        "exit": "Poistu", "next": "Seuraava", "prev": "Edellinen", "continue": "Jatka",
        "bookmarks": "Kirjanmerkit", "font": "Fontti", "delete": "Poista", "books": "Kirjat",
    },
    "et": {
        "ot": "Vana Testament", "nt": "Uus Testament", "select": "Vali", "back": "Tagasi",
        "exit": "Välju", "next": "Järgmine", "prev": "Eelmine", "continue": "Jätka",
        "bookmarks": "Järjehoidjad", "font": "Font", "delete": "Kustuta", "books": "Raamatud",
    },
    "lt": {
        "ot": "Senasis Testamentas", "nt": "Naujasis Testamentas", "select": "Pasirinkti", "back": "Atgal",
        "exit": "Išeiti", "next": "Kitas", "prev": "Ankst.", "continue": "Tęsti",
        "bookmarks": "Žymės", "add_bm": "Išsaugoti", "font": "Šriftas", "delete": "Ištrinti",
        "about": "Apie", "saved": "Išsaugota", "empty": "Tuščia", "menu": "Meniu", "books": "Knygos",
    },
    "lv": {
        "ot": "Vecā Derība", "nt": "Jaunā Derība", "select": "Izvēlēties", "back": "Atpakaļ",
        "exit": "Iziet", "next": "Nākamā", "prev": "Iepr.", "continue": "Turpināt",
        "bookmarks": "Grāmatzīmes", "font": "Fonts", "delete": "Dzēst", "books": "Grāmatas",
    },
    "hu": {
        "ot": "Ószövetség", "nt": "Újszövetség", "select": "Választ", "back": "Vissza",
        "exit": "Kilépés", "next": "Következő", "prev": "Előző", "continue": "Folytatás",
        "bookmarks": "Könyvjelzők", "font": "Betűméret", "delete": "Törlés", "books": "Könyvek",
    },
    "ro": {
        "ot": "Vechiul Testament", "nt": "Noul Testament", "select": "Alege", "back": "Înapoi",
        "exit": "Ieșire", "next": "Următor", "prev": "Ant.", "continue": "Continuă",
        "bookmarks": "Semne", "font": "Font", "delete": "Șterge", "books": "Cărți",
    },
    "sq": {
        "ot": "Dhjata e Vjetër", "nt": "Dhjata e Re", "select": "Zgjidh", "back": "Prapa",
        "exit": "Dil", "next": "Tjetër", "prev": "Parapr.", "continue": "Vazhdo",
        "bookmarks": "Faqerojtësit", "font": "Shkronjat", "delete": "Fshi", "books": "Librat",
    },
    "gr": {
        "ot": "Παλαιά Διαθήκη", "nt": "Καινή Διαθήκη", "select": "Επιλογή", "back": "Πίσω",
        "exit": "Έξοδος", "next": "Επόμ.", "prev": "Προηγ.", "continue": "Συνέχεια",
        "bookmarks": "Σελιδοδείκτες", "font": "Γραμματοσειρά", "delete": "Διαγραφή", "books": "Βιβλία",
    },
    "la": {
        "ot": "Vetus Testamentum", "nt": "Novum Testamentum", "select": "Elige", "back": "Retro",
        "exit": "Exi", "next": "Sequens", "prev": "Prior", "continue": "Perge",
        "bookmarks": "Notae", "font": "Litterae", "delete": "Dele", "books": "Libri",
    },
    "ca": {
        "ot": "Antic Testament", "nt": "Nou Testament", "select": "Tria", "back": "Enrere",
        "exit": "Surt", "next": "Següent", "prev": "Anterior", "continue": "Continua",
        "bookmarks": "Adreces", "font": "Lletra", "delete": "Suprimeix", "books": "Llibres",
    },
    "gl": {
        "ot": "Antigo Testamento", "nt": "Novo Testamento", "select": "Escoller", "back": "Atrás",
        "exit": "Saír", "next": "Seguinte", "prev": "Anterior", "continue": "Continuar",
        "bookmarks": "Marcadores", "font": "Fonte", "books": "Libros",
    },
    "eu": {
        "ot": "Itun Zaharra", "nt": "Itun Berria", "select": "Aukeratu", "back": "Atzera",
        "exit": "Irten", "next": "Hurrengoa", "prev": "Aurrekoa", "continue": "Jarraitu",
        "bookmarks": "Laster-markak", "books": "Liburuak",
    },
    "cy": {
        "ot": "Hen Destament", "nt": "Testament Newydd", "select": "Dewis", "back": "Yn ôl",
        "exit": "Gadael", "next": "Nesaf", "prev": "Blaenorol", "continue": "Parhau",
        "bookmarks": "Nodau tudalen", "books": "Llyfrau",
    },
    "ga": {
        "ot": "An Sean-Tiomna", "nt": "An Tiomna Nua", "select": "Roghnaigh", "back": "Siar",
        "exit": "Scoir", "next": "Ar aghaidh", "prev": "Roimhe", "continue": "Lean ar aghaidh",
        "bookmarks": "Leabharmharcanna", "books": "Leabhair",
    },
    "gd": {
        "ot": "An Seann Tiomnadh", "nt": "An Tiomnadh Nuadh", "select": "Tagh", "back": "Air ais",
        "exit": "Fàg", "next": "Air adhart", "prev": "Roimhe", "books": "Leabhraichean",
    },
    "eo": {
        "ot": "Malnova Testamento", "nt": "Nova Testamento", "select": "Elekti", "back": "Reen",
        "exit": "Eliri", "next": "Sekva", "prev": "Antaŭa", "continue": "Daŭrigi",
        "bookmarks": "Legosignoj", "font": "Tiparo", "delete": "Forigi", "books": "Libroj",
    },
    "mt": {
        "ot": "It-Testment il-Qadim", "nt": "It-Testment il-Ġdid", "select": "Agħżel", "back": "Lura",
        "exit": "Oħroġ", "next": "Li jmiss", "prev": "Ta' qabel", "books": "Kotba",
    },
    "tr": {
        "ot": "Eski Antlaşma", "nt": "Yeni Antlaşma", "select": "Seç", "back": "Geri",
        "exit": "Çıkış", "next": "Sonraki", "prev": "Önceki", "continue": "Devam",
        "bookmarks": "Yer İmleri", "add_bm": "Kaydet", "font": "Yazı Tipi", "delete": "Sil",
        "about": "Hakkında", "saved": "Kaydedildi", "empty": "Boş", "menu": "Menü", "books": "Kitaplar",
    },
    "az": {
        "ot": "Əhdi-Ətiq", "nt": "Əhdi-Cədid", "select": "Seç", "back": "Geri",
        "exit": "Çıxış", "next": "Növbəti", "prev": "Əvvəlki", "continue": "Davam et",
        "bookmarks": "Əlfəcinlər", "font": "Şrift", "delete": "Sil", "books": "Kitablar",
    },
    "kk": {
        "ot": "Көне Өсиет", "nt": "Жаңа Өсиет", "select": "Таңдау", "back": "Артқа",
        "exit": "Шығу", "next": "Келесі", "prev": "Алдыңғы", "continue": "Жалғастыру",
        "bookmarks": "Бетбелгілер", "font": "Қаріп", "delete": "Жою", "books": "Кітаптар",
    },
    "ky": {
        "ot": "Эски Келишим", "nt": "Жаңы Келишим", "select": "Тандоо", "back": "Артка",
        "exit": "Чыгуу", "next": "Кийинки", "prev": "Мурунку", "continue": "Улантуу",
        "bookmarks": "Кыстармалар", "font": "Шрифт", "books": "Китептер",
    },
    "uz": {
        "ot": "Eski Ahd", "nt": "Yangi Ahd", "select": "Tanlash", "back": "Orqaga",
        "exit": "Chiqish", "next": "Keyingi", "prev": "Oldingi", "continue": "Davom etish",
        "bookmarks": "Xatcho‘plar", "font": "Shrift", "books": "Kitoblar",
    },
    "tk": {
        "ot": "Köne Äht", "nt": "Täze Äht", "select": "Saýla", "back": "Yza",
        "exit": "Çyk", "next": "Indiki", "prev": "Öňki", "books": "Kitaplar",
    },
    "tt": {
        "ot": "Иске Гаһед", "nt": "Яңа Гаһед", "select": "Сайлау", "back": "Артка",
        "exit": "Чыгу", "next": "Киләсе", "prev": "Алдагы", "continue": "Дәвам итү",
        "bookmarks": "Кыстыргычлар", "font": "Шрифт", "books": "Китаплар",
    },
    "ba": {
        "ot": "Иҫке Ғәһет", "nt": "Яңы Ғәһет", "select": "Һайлау", "back": "Артҡа",
        "exit": "Сығыу", "next": "Киләһе", "prev": "Алдағы", "books": "Китаптар",
    },
    "cv": {
        "ot": "Кивӗ Халал", "nt": "Ҫӗнӗ Халал", "select": "Суйла", "back": "Каялла",
        "exit": "Тух", "next": "Тепӗр", "prev": "Унчченхи", "books": "Кӗнекесем",
    },
    "ce": {
        "ot": "Шира Весет", "nt": "Керла Весет", "select": "Харжа", "back": "Юха",
        "exit": "Аравала", "next": "ТӀаьхьара", "prev": "Хьалхара", "books": "Жайнаш",
    },
    "ug": {
        "ot": "كونا ئەھدە", "nt": "يېڭى ئەھدە", "back": "قايتىش", "exit": "چىقىش", "books": "كىتابلار",
    },
    "hy": {
        "ot": "Հին Կտակարան", "nt": "Նոր Կտակարան", "select": "Ընտրել", "back": "Հետ",
        "exit": "Ելք", "next": "Հաջորդ", "prev": "Նախորդ", "continue": "Շարունակել",
        "bookmarks": "Էջանիշեր", "font": "Տառատեսակ", "books": "Գրքեր",
    },
    "ka": {
        "ot": "ძველი აღთქმა", "nt": "ახალი აღთქმა", "select": "არჩევა", "back": "უკან",
        "exit": "გასვლა", "next": "შემდეგი", "prev": "წინა", "continue": "გაგრძელება",
        "bookmarks": "სანიშნეები", "font": "შრიფტი", "books": "წიგნები",
    },
    "ara": {
        "ot": "العهد القديم", "nt": "العهد الجديد", "select": "اختيار", "back": "رجوع",
        "exit": "خروج", "next": "التالي", "prev": "السابق", "continue": "متابعة",
        "bookmarks": "الإشارات", "add_bm": "حفظ", "font": "الخط", "delete": "حذف",
        "about": "حول", "saved": "تم الحفظ", "empty": "فارغ", "menu": "القائمة", "books": "الأسفار",
    },
    "heb": {
        "ot": "הברית הישנה", "nt": "הברית החדשה", "select": "בחר", "back": "חזור",
        "exit": "יציאה", "next": "הבא", "prev": "הקודם", "continue": "המשך",
        "bookmarks": "סימניות", "add_bm": "שמור", "font": "גופן", "delete": "מחק",
        "about": "אודות", "saved": "נשמר", "empty": "ריק", "menu": "תפריט", "books": "ספרים",
    },
    "syr": {
        "ot": "ܕܝܬܝܩܝ ܥܬܝܩܬܐ", "nt": "ܕܝܬܝܩܝ ܚܕܬܐ", "books": "ܣܦܪ̈ܐ",
    },
    "fa": {
        "ot": "عهد عتیق", "nt": "عهد جدید", "select": "انتخاب", "back": "بازگشت",
        "exit": "خروج", "next": "بعدی", "prev": "قبلی", "continue": "ادامه",
        "bookmarks": "نشانک‌ها", "font": "قلم", "delete": "حذف", "books": "کتاب‌ها",
    },
    "tg": {
        "ot": "Аҳди Қадим", "nt": "Аҳди Ҷадид", "select": "Интихоб", "back": "Бозгашт",
        "exit": "Баромад", "next": "Оянда", "prev": "Қаблӣ", "books": "Китобҳо",
    },
    "ku": {
        "ot": "Peymana Kevin", "nt": "Peymana Nû", "select": "Hilbijêre", "back": "Paşve",
        "exit": "Derkeve", "next": "Pêşve", "prev": "Berê", "books": "Pirtûk",
    },
    "ps": {
        "ot": "زړه ژمنه", "nt": "نوې ژمنه", "back": "بېرته", "exit": "وتل", "books": "کتابونه",
    },
    "ur": {
        "ot": "عہدِ عتیق", "nt": "عہدِ جدید", "select": "منتخب", "back": "واپس",
        "exit": "بند کریں", "next": "اگلا", "prev": "پچھلا", "continue": "جاری رکھیں",
        "bookmarks": "بک مارکس", "font": "فونٹ", "books": "کتابیں",
    },
    "sd": {
        "ot": "پراڻو عهدنامو", "nt": "نئون عهدنامو", "back": "واپس", "exit": "ٻاهر", "books": "ڪتاب",
    },
    "hin": {
        "ot": "पुराना नियम", "nt": "नया नियम", "select": "चुनें", "back": "वापस",
        "exit": "बाहर", "next": "अगला", "prev": "पिछला", "continue": "जारी रखें",
        "bookmarks": "बुकमार्क", "font": "फ़ॉन्ट", "delete": "हटाएं", "books": "पुस्तकें",
    },
    "bn": {
        "ot": "পুরাতন নিয়ম", "nt": "নতুন নিয়ম", "select": "নির্বাচন", "back": "পিছনে",
        "exit": "বাহির", "next": "পরবর্তী", "prev": "পূর্ববর্তী", "continue": "চালিয়ে যান",
        "bookmarks": "বুকমার্ক", "font": "ফন্ট", "books": "পুস্তক",
    },
    "as": {
        "ot": "পুৰণি নিয়ম", "nt": "নতুন নিয়ম", "back": "পিছলৈ", "exit": "প্ৰস্থান", "books": "কিতাপ",
    },
    "pa": {
        "ot": "ਪੁਰਾਣਾ ਨੇਮ", "nt": "ਨਵਾਂ ਨੇਮ", "select": "ਚੁਣੋ", "back": "ਪਿੱਛੇ",
        "exit": "ਬਾਹਰ", "next": "ਅਗਲਾ", "prev": "ਪਿਛਲਾ", "books": "ਪੁਸਤਕਾਂ",
    },
    "gu": {
        "ot": "જૂનો કરાર", "nt": "નવો કરાર", "select": "પસંદ", "back": "પાછા",
        "exit": "બહાર", "next": "આગળ", "prev": "પાછળ", "books": "પુસ્તકો",
    },
    "mr": {
        "ot": "जुना करार", "nt": "नवा करार", "select": "निवडा", "back": "मागे",
        "exit": "बाहेर", "next": "पुढील", "prev": "मागील", "books": "पुस्तके",
    },
    "ne": {
        "ot": "पुरानो करार", "nt": "नयाँ करार", "select": "छान्नुहोस्", "back": "पछाडि",
        "exit": "बाहिर", "next": "अर्को", "prev": "अघिल्लो", "books": "पुस्तकहरू",
    },
    "or": {
        "ot": "ପୁରାତନ ନିୟମ", "nt": "ନୂତନ ନିୟମ", "back": "ପଛକୁ", "exit": "ପ୍ରସ୍ଥାନ", "books": "ପୁସ୍ତକ",
    },
    "tam": {
        "ot": "பழைய ஏற்பாடு", "nt": "புதிய ஏற்பாடு", "select": "தேர்வு", "back": "பின்",
        "exit": "வெளியேறு", "next": "அடுத்து", "prev": "முந்தைய", "continue": "தொடர்க",
        "bookmarks": "புக்மார்க்", "books": "புத்தகங்கள்",
    },
    "te": {
        "ot": "పాత నిబంధన", "nt": "కొత్త నిబంధన", "select": "ఎంచుకో", "back": "వెనుకకు",
        "exit": "నిష్క్రమించు", "next": "తదుపరి", "prev": "మునుపటి", "books": "పుస్తకాలు",
    },
    "kn": {
        "ot": "ಹಳೆಯ ಒಡಂಬಡಿಕೆ", "nt": "ಹೊಸ ಒಡಂಬಡಿಕೆ", "select": "ಆಯ್ಕೆ", "back": "ಹಿಂದೆ",
        "exit": "ನಿರ್ಗಮಿಸಿ", "next": "ಮುಂದೆ", "prev": "ಹಿಂದಿನ", "books": "ಪುಸ್ತಕಗಳು",
    },
    "ml": {
        "ot": "പഴയ നിയമം", "nt": "പുതിയ നിയമം", "select": "തിരഞ്ഞെടുക്കുക", "back": "തിരികെ",
        "exit": "പുറത്ത്", "next": "അടുത്തത്", "prev": "മുമ്പത്തേത്", "books": "പുസ്തകങ്ങൾ",
    },
    "si": {
        "ot": "පරණ ගිවිසුම", "nt": "අලුත් ගිවිසුම", "back": "ආපසු", "exit": "පිටවන්න", "books": "පොත්",
    },
    "th": {
        "ot": "พันธสัญญาเดิม", "nt": "พันธสัญญาใหม่", "select": "เลือก", "back": "กลับ",
        "exit": "ออก", "next": "ถัดไป", "prev": "ก่อนหน้า", "continue": "อ่านต่อ",
        "bookmarks": "บุ๊กมาร์ก", "font": "ขนาดอักษร", "books": "หนังสือ",
    },
    "lo": {
        "ot": "ພຣະສັນຍາເດີມ", "nt": "ພຣະສັນຍາໃໝ່", "back": "ກັບຄືນ", "exit": "ອອກ", "books": "ພຣະທຳ",
    },
    "km": {
        "ot": "សម្ព័ន្ធមេត្រីចាស់", "nt": "សម្ព័ន្ធមេត្រីថ្មី", "back": "ត្រឡប់", "exit": "ចាកចេញ", "books": "គម្ពីរ",
    },
    "my": {
        "ot": "ဓမ္မဟောင်းကျမ်း", "nt": "ဓမ္မသစ်ကျမ်း", "back": "နောက်သို့", "exit": "ထွက်ရန်", "books": "ကျမ်းများ",
    },
    "vi": {
        "ot": "Cựu Ước", "nt": "Tân Ước", "select": "Chọn", "back": "Quay lại",
        "exit": "Thoát", "next": "Sau", "prev": "Trước", "continue": "Đọc tiếp",
        "bookmarks": "Đánh dấu", "font": "Cỡ chữ", "delete": "Xóa", "books": "Sách",
    },
    "zh": {
        "ot": "旧约", "nt": "新约", "select": "选择", "back": "返回",
        "exit": "退出", "next": "下一章", "prev": "上一章", "continue": "继续阅读",
        "bookmarks": "书签", "add_bm": "加书签", "font": "字号", "delete": "删除",
        "about": "关于", "font_s": "小", "font_m": "中", "font_l": "大",
        "saved": "已保存", "empty": "无书签", "menu": "主菜单", "books": "书卷",
    },
    "jap": {
        "ot": "旧約聖書", "nt": "新約聖書", "select": "選択", "back": "戻る",
        "exit": "終了", "next": "次へ", "prev": "前へ", "continue": "続きを読む",
        "bookmarks": "しおり", "add_bm": "登録", "font": "文字サイズ", "delete": "削除",
        "about": "情報", "font_s": "小", "font_m": "中", "font_l": "大",
        "saved": "保存しました", "empty": "なし", "menu": "メニュー", "books": "書巻",
    },
    "ko": {
        "ot": "구약성경", "nt": "신약성경", "select": "선택", "back": "뒤로",
        "exit": "종료", "next": "다음", "prev": "이전", "continue": "이어서 읽기",
        "bookmarks": "북마크", "add_bm": "추가", "font": "글자 크기", "delete": "삭제",
        "about": "정보", "font_s": "작게", "font_m": "보통", "font_l": "크게",
        "saved": "저장됨", "empty": "비어 있음", "menu": "메뉴", "books": "성경 목록",
    },
    "mn": {
        "ot": "Хуучин Гэрээ", "nt": "Шинэ Гэрээ", "select": "Сонгох", "back": "Буцах",
        "exit": "Гарах", "next": "Дараах", "prev": "Өмнөх", "books": "Номууд",
    },
    "id": {
        "ot": "Perjanjian Lama", "nt": "Perjanjian Baru", "select": "Pilih", "back": "Kembali",
        "exit": "Keluar", "next": "Berikut", "prev": "Sebel.", "continue": "Lanjutkan",
        "bookmarks": "Markah", "font": "Huruf", "delete": "Hapus", "books": "Kitab",
    },
    "ms": {
        "ot": "Perjanjian Lama", "nt": "Perjanjian Baru", "select": "Pilih", "back": "Kembali",
        "exit": "Keluar", "next": "Seterusnya", "prev": "Sebelum", "continue": "Teruskan",
        "bookmarks": "Penanda", "font": "Fon", "books": "Kitab",
    },
    "jv": {
        "ot": "Prajanjian Lawas", "nt": "Prajanjian Anyar", "select": "Pilih", "back": "Bali",
        "exit": "Metu", "next": "Sabanjure", "prev": "Sadurunge", "books": "Kitab",
    },
    "su": {
        "ot": "Perjangjian Heubeul", "nt": "Perjangjian Anyar", "select": "Pilih", "back": "Balik",
        "exit": "Kaluar", "books": "Kitab",
    },
    "tl": {
        "ot": "Lumang Tipan", "nt": "Bagong Tipan", "select": "Piliin", "back": "Bumalik",
        "exit": "Lumabas", "next": "Susunod", "prev": "Nakaraan", "continue": "Ituloy",
        "bookmarks": "Mga Bookmark", "books": "Mga Aklat",
    },
    "ceb": {
        "ot": "Daang Tugon", "nt": "Bag-ong Tugon", "select": "Pili", "back": "Balik",
        "exit": "Gawas", "next": "Sunod", "prev": "Miagi", "books": "Mga Basahon",
    },
    "mi": {
        "ot": "Te Kawenata Tawhito", "nt": "Te Kawenata Hou", "back": "Hoki", "exit": "Puta", "books": "Pukapuka",
    },
    "am": {
        "ot": "ብሉይ ኪዳን", "nt": "አዲስ ኪዳን", "select": "ምረጥ", "back": "ተመለስ",
        "exit": "ውጣ", "next": "ቀጣይ", "prev": "ቀዳሚ", "books": "መጻሕፍት",
    },
    "ti": {
        "ot": "ብሉይ ኪዳን", "nt": "ሓዲሽ ኪዳን", "back": "ተመለስ", "exit": "ውጻእ", "books": "መጻሕፍቲ",
    },
    "om": {
        "ot": "Kakuu Moofaa", "nt": "Kakuu Haaraa", "back": "Deebi'i", "exit": "Ba'i", "books": "Kitaabota",
    },
    "so": {
        "ot": "Axdigii Hore", "nt": "Axdiga Cusub", "select": "Dooro", "back": "Dib",
        "exit": "Ka bax", "next": "Xiga", "prev": "Hore", "books": "Kutubta",
    },
    "sw": {
        "ot": "Agano la Kale", "nt": "Agano Jipya", "select": "Chagua", "back": "Rudi",
        "exit": "Toka", "next": "Ifuatayo", "prev": "Iliyopita", "continue": "Endelea",
        "bookmarks": "Alamisho", "font": "Herufi", "delete": "Futa", "books": "Vitabu",
    },
    "ha": {
        "ot": "Tsohon Alkawari", "nt": "Sabon Alkawari", "select": "Zaɓa", "back": "Koma",
        "exit": "Fita", "next": "Gaba", "prev": "Baya", "books": "Littattafai",
    },
    "yo": {
        "ot": "Májẹ̀mú Láéláé", "nt": "Májẹ̀mú Tuntun", "select": "Yan", "back": "Pada",
        "exit": "Jade", "next": "Tókàn", "prev": "Tẹ́lẹ̀", "books": "Àwọn Ìwé",
    },
    "ig": {
        "ot": "Agba Ochie", "nt": "Agba Ọhụrụ", "select": "Họrọ", "back": "Azụ",
        "exit": "Pụọ", "next": "Ọzọ", "prev": "Gara aga", "books": "Akwụkwọ",
    },
    "ln": {
        "ot": "Kondimana ya Kala", "nt": "Kondimana ya Sika", "back": "Zonga", "exit": "Bima", "books": "Mikanda",
    },
    "rw": {
        "ot": "Isezerano rya Kera", "nt": "Isezerano Rishya", "select": "Hitamo", "back": "Subira",
        "exit": "Sohoka", "next": "Ibikurikira", "prev": "Ibibanza", "books": "Ibitabo",
    },
    "mg": {
        "ot": "Testamenta Taloha", "nt": "Testamenta Vaovao", "select": "Fidio", "back": "Hiverina",
        "exit": "Hivoaka", "next": "Manaraka", "prev": "Teo aloha", "books": "Boky",
    },
    "sn": {
        "ot": "Testamende Yekare", "nt": "Testamende Itsva", "select": "Sarudza", "back": "Dzoka",
        "exit": "Buda", "books": "Mabhuku",
    },
    "zu": {
        "ot": "ITestamente Elidala", "nt": "ITestamente Elisha", "select": "Khetha", "back": "Emuva",
        "exit": "Phuma", "next": "Okulandelayo", "prev": "Okwedlule", "books": "Izincwadi",
    },
    "xh": {
        "ot": "ITestamente Endala", "nt": "ITestamente Entsha", "select": "Khetha", "back": "Emva",
        "exit": "Phuma", "books": "Iincwadi",
    },
    "ht": {
        "ot": "Ansyen Testaman", "nt": "Nouvo Testaman", "select": "Chwazi", "back": "Retounen",
        "exit": "Soti", "next": "Pwochen", "prev": "Anvan", "books": "Liv yo",
    },
    "gn": {
        "ot": "Ñe'ẽngue Ymaveguare", "nt": "Ñe'ẽngue Pyahu", "back": "Jevy", "exit": "Sẽ", "books": "Aranduka",
    },
    "qu": {
        "ot": "Ñawpa Rimanakuy", "nt": "Musuq Rimanakuy", "back": "Kutiy", "exit": "Lluqsiy", "books": "Qillqakuna",
    },
}


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    langs = json.loads((root / "config" / "languages.json").read_text(encoding="utf-8"))
    out: dict[str, dict[str, str]] = {"_default": DEFAULT_UI}
    missing = []
    for entry in langs:
        code = entry["code"]
        if code not in LANG_UI:
            missing.append(code)
            out[code] = {}
        else:
            out[code] = LANG_UI[code]
    if missing:
        raise RuntimeError(f"Missing UI entries for: {missing}")
    dst = root / "config" / "ui_strings.json"
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {dst} with all {len(langs)} languages!")


if __name__ == "__main__":
    main()

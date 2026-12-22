/* Translations of the labels added by sailfish.js.
   The language followed is that of Firefox's interface; French is the source
   language (the keys), English is used for any missing language.
   To add a language: add its code to LANGUES and one column to each row,
   in the same order. */
(function () {
  const LANGUES = ["en", "de", "es", "it", "pt", "nl", "pl", "ru", "fi", "sv", "zh"];
  const TEXTES = {
    "Compte Firefox": ["Firefox account", "Firefox-Konto", "Cuenta de Firefox", "Account Firefox", "Conta Firefox", "Firefox-account", "Konto Firefoksa", "Аккаунт Firefox", "Firefox-tili", "Firefox-konto", "Firefox 账户"],
    "Nouvelle fenêtre": ["New window", "Neues Fenster", "Nueva ventana", "Nuova finestra", "Nova janela", "Nieuw venster", "Nowe okno", "Новое окно", "Uusi ikkuna", "Nytt fönster", "新建窗口"],
    "Groupes d’onglets": ["Tab groups", "Tab-Gruppen", "Grupos de pestañas", "Gruppi di schede", "Grupos de separadores", "Tabbladgroepen", "Grupy kart", "Группы вкладок", "Välilehtiryhmät", "Flikgrupper", "标签页组"],
    "Créer un nouveau profil": ["Create a new profile", "Neues Profil erstellen", "Crear un perfil nuevo", "Crea un nuovo profilo", "Criar um novo perfil", "Nieuw profiel aanmaken", "Utwórz nowy profil", "Создать новый профиль", "Luo uusi profiili", "Skapa en ny profil", "新建配置文件"],
    "Enregistrer sous…": ["Save as…", "Speichern unter…", "Guardar como…", "Salva con nome…", "Guardar como…", "Opslaan als…", "Zapisz jako…", "Сохранить как…", "Tallenna nimellä…", "Spara som…", "另存为…"],
    "Zoom avant": ["Zoom in", "Vergrößern", "Aumentar", "Ingrandisci", "Ampliar", "Inzoomen", "Powiększ", "Увеличить", "Lähennä", "Zooma in", "放大"],
    "Zoom arrière": ["Zoom out", "Verkleinern", "Reducir", "Riduci", "Reduzir", "Uitzoomen", "Pomniejsz", "Уменьшить", "Loitonna", "Zooma ut", "缩小"],
    "Taille normale": ["Actual size", "Normale Größe", "Tamaño normal", "Dimensioni normali", "Tamanho normal", "Normale grootte", "Rozmiar domyślny", "Обычный размер", "Todellinen koko", "Verklig storlek", "实际大小"],
    "Plein écran": ["Full screen", "Vollbild", "Pantalla completa", "Schermo intero", "Ecrã inteiro", "Volledig scherm", "Pełny ekran", "Полный экран", "Koko näyttö", "Helskärm", "全屏"],
    "Outils supplémentaires": ["More tools", "Weitere Werkzeuge", "Más herramientas", "Altri strumenti", "Mais ferramentas", "Meer hulpmiddelen", "Więcej narzędzi", "Другие инструменты", "Lisää työkaluja", "Fler verktyg", "更多工具"],
    "Aide et signalements": ["Help and feedback", "Hilfe und Feedback", "Ayuda y comentarios", "Aiuto e segnalazioni", "Ajuda e comentários", "Hulp en feedback", "Pomoc i opinie", "Справка и отзывы", "Ohje ja palaute", "Hjälp och återkoppling", "帮助与反馈"],
    "Mettre à jour Firefox": ["Update Firefox", "Firefox aktualisieren", "Actualizar Firefox", "Aggiorna Firefox", "Atualizar o Firefox", "Firefox bijwerken", "Zaktualizuj Firefoksa", "Обновить Firefox", "Päivitä Firefox", "Uppdatera Firefox", "更新 Firefox"],
    "Voir davantage": ["See more", "Mehr anzeigen", "Ver más", "Mostra altro", "Ver mais", "Meer tonen", "Pokaż więcej", "Показать ещё", "Näytä lisää", "Visa mer", "查看更多"],
    "Fermer": ["Close", "Schließen", "Cerrar", "Chiudi", "Fechar", "Sluiten", "Zamknij", "Закрыть", "Sulje", "Stäng", "关闭"],
    "Choisir les boutons de la barre": ["Choose the toolbar buttons", "Schaltflächen der Leiste wählen", "Elegir los botones de la barra", "Scegli i pulsanti della barra", "Escolher os botões da barra", "Knoppen van de werkbalk kiezen", "Wybierz przyciski paska", "Выбрать кнопки панели", "Valitse palkin painikkeet", "Välj knappar i fältet", "选择工具栏按钮"],
    "Traduction indisponible sur cette page": ["Translation is not available on this page", "Übersetzung auf dieser Seite nicht verfügbar", "Traducción no disponible en esta página", "Traduzione non disponibile in questa pagina", "Tradução indisponível nesta página", "Vertaling niet beschikbaar op deze pagina", "Tłumaczenie niedostępne na tej stronie", "Перевод недоступен на этой странице", "Käännös ei ole käytettävissä tällä sivulla", "Översättning är inte tillgänglig på den här sidan", "此页面无法翻译"],
    "Page d’origine rétablie": ["Original page restored", "Originalseite wiederhergestellt", "Página original restaurada", "Pagina originale ripristinata", "Página original reposta", "Oorspronkelijke pagina hersteld", "Przywrócono oryginalną stronę", "Исходная страница восстановлена", "Alkuperäinen sivu palautettu", "Originalsidan återställd", "已恢复原始页面"],
    "Langue de la page non reconnue ou non prise en charge": ["Page language not recognised or not supported", "Sprache der Seite nicht erkannt oder nicht unterstützt", "Idioma de la página no reconocido o no compatible", "Lingua della pagina non riconosciuta o non supportata", "Idioma da página não reconhecido ou não suportado", "Taal van de pagina niet herkend of niet ondersteund", "Język strony nierozpoznany lub nieobsługiwany", "Язык страницы не распознан или не поддерживается", "Sivun kieltä ei tunnistettu tai sitä ei tueta", "Sidans språk känns inte igen eller stöds inte", "无法识别或不支持此页面的语言"],
    "La page est déjà en %s": ["The page is already in %s", "Die Seite ist bereits in %s", "La página ya está en %s", "La pagina è già in %s", "A página já está em %s", "De pagina is al in %s", "Strona jest już w języku %s", "Страница уже на языке %s", "Sivu on jo kielellä %s", "Sidan är redan på %s", "页面已是 %s"],
    "Traduction": ["Translating", "Übersetzung", "Traducción", "Traduzione", "Tradução", "Vertaling", "Tłumaczenie", "Перевод", "Käännös", "Översättning", "翻译"],
    "La traduction a échoué": ["Translation failed", "Übersetzung fehlgeschlagen", "La traducción ha fallado", "Traduzione non riuscita", "A tradução falhou", "Vertaling mislukt", "Tłumaczenie nie powiodło się", "Не удалось перевести", "Käännös epäonnistui", "Översättningen misslyckades", "翻译失败"],
    "Ouvrir ce lien dans une autre application ?": ["Open this link in another application?", "Diesen Link in einer anderen Anwendung öffnen?", "¿Abrir este enlace en otra aplicación?", "Aprire questo link in un’altra applicazione?", "Abrir esta ligação noutra aplicação?", "Deze koppeling in een andere toepassing openen?", "Otworzyć ten odnośnik w innej aplikacji?", "Открыть эту ссылку в другом приложении?", "Avataanko tämä linkki toisessa sovelluksessa?", "Öppna den här länken i ett annat program?", "要在其他应用中打开此链接吗？"],
    "Ouvrir": ["Open", "Öffnen", "Abrir", "Apri", "Abrir", "Openen", "Otwórz", "Открыть", "Avaa", "Öppna", "打开"],
    "Avancer": ["Forward", "Vor", "Adelante", "Avanti", "Avançar", "Vooruit", "Dalej", "Вперёд", "Eteenpäin", "Framåt", "前进"],
    "Accueil": ["Home", "Startseite", "Inicio", "Pagina iniziale", "Início", "Startpagina", "Strona startowa", "Домой", "Aloitussivu", "Startsida", "主页"],
    "Fermer l’onglet": ["Close tab", "Tab schließen", "Cerrar pestaña", "Chiudi scheda", "Fechar separador", "Tabblad sluiten", "Zamknij kartę", "Закрыть вкладку", "Sulje välilehti", "Stäng flik", "关闭标签页"],
    "Marquer cette page": ["Bookmark this page", "Lesezeichen hinzufügen", "Añadir a marcadores", "Aggiungi ai segnalibri", "Adicionar aos marcadores", "Bladwijzer maken", "Dodaj zakładkę", "Добавить в закладки", "Lisää kirjanmerkki", "Bokmärk sidan", "添加书签"],
    "Rechercher dans la page": ["Find in page", "Seite durchsuchen", "Buscar en la página", "Trova nella pagina", "Localizar na página", "Zoeken op pagina", "Znajdź na stronie", "Найти на странице", "Etsi sivulta", "Sök på sidan", "在页面中查找"],
    "Mode lecture": ["Reader view", "Leseansicht", "Vista de lectura", "Modalità lettura", "Vista de leitura", "Lezerweergave", "Tryb czytania", "Режим чтения", "Lukunäkymä", "Läsvy", "阅读模式"],
    "Version ordinateur / mobile": ["Desktop / mobile site", "Desktop- / Mobilversion", "Versión de escritorio / móvil", "Versione desktop / mobile", "Versão computador / móvel", "Desktop- / mobiele versie", "Wersja na komputer / telefon", "Версия для ПК / мобильная", "Työpöytä- / mobiiliversio", "Dator- / mobilversion", "桌面版 / 移动版"],
    "Historique": ["History", "Chronik", "Historial", "Cronologia", "Histórico", "Geschiedenis", "Historia", "История", "Historia", "Historik", "历史记录"],
    "Téléchargements": ["Downloads", "Downloads", "Descargas", "Download", "Transferências", "Downloads", "Pobrane", "Загрузки", "Lataukset", "Hämtningar", "下载"],
    "Capture de la page": ["Take a screenshot", "Bildschirmfoto", "Captura de la página", "Screenshot della pagina", "Captura da página", "Schermafdruk", "Zrzut strony", "Снимок страницы", "Kuvakaappaus", "Skärmbild", "网页截图"],
    "Paramètres": ["Settings", "Einstellungen", "Ajustes", "Impostazioni", "Definições", "Instellingen", "Ustawienia", "Настройки", "Asetukset", "Inställningar", "设置"],
    "Paysage / portrait": ["Landscape / portrait", "Quer- / Hochformat", "Horizontal / vertical", "Orizzontale / verticale", "Horizontal / vertical", "Liggend / staand", "Poziomo / pionowo", "Альбомная / книжная", "Vaaka / pysty", "Liggande / stående", "横屏 / 竖屏"],
    "Vidéo en paysage": ["Landscape video", "Video im Querformat", "Vídeo en horizontal", "Video in orizzontale", "Vídeo na horizontal", "Video liggend", "Wideo w poziomie", "Видео в альбомном режиме", "Video vaakasuunnassa", "Video i liggande läge", "横屏视频"],
    "Traduire la page": ["Translate page", "Seite übersetzen", "Traducir la página", "Traduci pagina", "Traduzir página", "Pagina vertalen", "Przetłumacz stronę", "Перевести страницу", "Käännä sivu", "Översätt sidan", "翻译页面"],
    "Rouvrir l’onglet fermé": ["Reopen closed tab", "Geschlossenen Tab wieder öffnen", "Reabrir pestaña cerrada", "Riapri scheda chiusa", "Reabrir separador fechado", "Gesloten tabblad heropenen", "Przywróć zamkniętą kartę", "Открыть закрытую вкладку", "Avaa suljettu välilehti", "Öppna stängd flik igen", "重新打开关闭的标签页"],
    "Haut de la page": ["Top of page", "Seitenanfang", "Inicio de la página", "Inizio pagina", "Topo da página", "Bovenkant pagina", "Początek strony", "В начало страницы", "Sivun alkuun", "Sidans början", "页面顶部"],
    "Bas de la page": ["Bottom of page", "Seitenende", "Final de la página", "Fine pagina", "Fundo da página", "Onderkant pagina", "Koniec strony", "В конец страницы", "Sivun loppuun", "Sidans slut", "页面底部"],
    "Actualiser": ["Reload", "Neu laden", "Recargar", "Ricarica", "Recarregar", "Vernieuwen", "Odśwież", "Обновить", "Päivitä", "Läs om", "刷新"],
    "Enregistrer la page": ["Save page", "Seite speichern", "Guardar página", "Salva pagina", "Guardar página", "Pagina opslaan", "Zapisz stronę", "Сохранить страницу", "Tallenna sivu", "Spara sidan", "保存页面"],
    "Imprimer": ["Print", "Drucken", "Imprimir", "Stampa", "Imprimir", "Afdrukken", "Drukuj", "Печать", "Tulosta", "Skriv ut", "打印"],
    "Quitter": ["Quit", "Beenden", "Salir", "Esci", "Sair", "Afsluiten", "Zakończ", "Выйти", "Lopeta", "Avsluta", "退出"],
    "Nouvelle fenêtre privée": ["New private window", "Neues privates Fenster", "Nueva ventana privada", "Nuova finestra anonima", "Nova janela privada", "Nieuw privévenster", "Nowe okno prywatne", "Новое приватное окно", "Uusi yksityinen ikkuna", "Nytt privat fönster", "新建隐私窗口"],
    "Extensions et thèmes": ["Extensions and themes", "Erweiterungen und Themes", "Extensiones y temas", "Estensioni e temi", "Extensões e temas", "Extensies en thema’s", "Rozszerzenia i motywy", "Расширения и темы", "Laajennukset ja teemat", "Tillägg och teman", "扩展和主题"],
    "Mots de passe": ["Passwords", "Passwörter", "Contraseñas", "Password", "Palavras-passe", "Wachtwoorden", "Hasła", "Пароли", "Salasanat", "Lösenord", "密码"],
    "Retour": ["Back", "Zurück", "Atrás", "Indietro", "Retroceder", "Terug", "Wstecz", "Назад", "Takaisin", "Bakåt", "后退"],
    "Champ d’adresse (toujours présent)": ["Address field (always present)", "Adressfeld (immer vorhanden)", "Campo de dirección (siempre presente)", "Campo indirizzo (sempre presente)", "Campo de endereço (sempre presente)", "Adresveld (altijd aanwezig)", "Pole adresu (zawsze obecne)", "Адресная строка (всегда на месте)", "Osoitekenttä (aina näkyvissä)", "Adressfält (finns alltid)", "地址栏（始终显示）"],
    "Recharger / arrêter": ["Reload / stop", "Neu laden / stoppen", "Recargar / detener", "Ricarica / interrompi", "Recarregar / parar", "Vernieuwen / stoppen", "Odśwież / zatrzymaj", "Обновить / остановить", "Päivitä / pysäytä", "Läs om / stoppa", "刷新 / 停止"],
    "Nouvel onglet": ["New tab", "Neuer Tab", "Nueva pestaña", "Nuova scheda", "Novo separador", "Nieuw tabblad", "Nowa karta", "Новая вкладка", "Uusi välilehti", "Ny flik", "新建标签页"],
    "Liste des onglets": ["Tab list", "Tab-Liste", "Lista de pestañas", "Elenco schede", "Lista de separadores", "Tabbladenlijst", "Lista kart", "Список вкладок", "Välilehtiluettelo", "Fliklista", "标签页列表"],
    "Appui long pour choisir des boutons": ["Long press to choose buttons", "Lange drücken, um Schaltflächen zu wählen", "Mantén pulsado para elegir botones", "Tieni premuto per scegliere i pulsanti", "Toque longo para escolher botões", "Lang indrukken om knoppen te kiezen", "Przytrzymaj, aby wybrać przyciski", "Долгое нажатие — выбор кнопок", "Valitse painikkeet pitkällä painalluksella", "Tryck länge för att välja knappar", "长按以选择按钮"],
    "Dans la barre · toucher le nom pour retirer, ↑ ↓ pour l’ordre": ["In the bar · tap the name to remove, ↑ ↓ to reorder", "In der Leiste · Namen antippen zum Entfernen, ↑ ↓ für die Reihenfolge", "En la barra · toca el nombre para quitar, ↑ ↓ para ordenar", "Nella barra · tocca il nome per rimuovere, ↑ ↓ per l’ordine", "Na barra · tocar no nome para remover, ↑ ↓ para ordenar", "In de balk · tik op de naam om te verwijderen, ↑ ↓ voor de volgorde", "Na pasku · dotknij nazwy, aby usunąć, ↑ ↓ zmienia kolejność", "На панели · нажмите на название, чтобы убрать, ↑ ↓ — порядок", "Palkissa · poista napauttamalla nimeä, ↑ ↓ muuttaa järjestystä", "I fältet · tryck på namnet för att ta bort, ↑ ↓ för ordningen", "已在栏中 · 点按名称移除，↑ ↓ 调整顺序"],
    "Disponibles · toucher pour ajouter": ["Available · tap to add", "Verfügbar · antippen zum Hinzufügen", "Disponibles · toca para añadir", "Disponibili · tocca per aggiungere", "Disponíveis · tocar para adicionar", "Beschikbaar · tik om toe te voegen", "Dostępne · dotknij, aby dodać", "Доступные · нажмите, чтобы добавить", "Saatavilla · lisää napauttamalla", "Tillgängliga · tryck för att lägga till", "可用 · 点按添加"],
    "Boutons des barres": ["Toolbar buttons", "Schaltflächen der Leisten", "Botones de las barras", "Pulsanti delle barre", "Botões das barras", "Knoppen van de balken", "Przyciski pasków", "Кнопки панелей", "Palkkien painikkeet", "Fältens knappar", "工具栏按钮"],
    "Par défaut": ["Default", "Standard", "Por defecto", "Predefiniti", "Predefinição", "Standaard", "Domyślne", "По умолчанию", "Oletus", "Standard", "默认"],
    "Barre principale": ["Main bar", "Hauptleiste", "Barra principal", "Barra principale", "Barra principal", "Hoofdbalk", "Pasek główny", "Основная панель", "Pääpalkki", "Huvudfält", "主工具栏"],
    "Barre supplémentaire": ["Extra bar", "Zusatzleiste", "Barra adicional", "Barra aggiuntiva", "Barra adicional", "Extra balk", "Pasek dodatkowy", "Дополнительная панель", "Lisäpalkki", "Extrafält", "附加工具栏"],
  };
  let langue = "en";
  try {
    langue = Services.locale.appLocaleAsBCP47.toLowerCase().split("-")[0];
  } catch (e) {}
  const colonne = LANGUES.indexOf(langue);
  window.sailfishT = function (texte) {
    if (langue == "fr") {
      return texte;
    }
    const ligne = TEXTES[texte];
    return (ligne && ligne[colonne < 0 ? 0 : colonne]) || texte;
  };
  window.sailfishT.cles = Object.keys(TEXTES);
})();

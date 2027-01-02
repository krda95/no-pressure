Rewolwer – specyfikacja implementacji MVP

Aktualizacja 2026-12-28: opcjonalny tekstowy gracz AI opisany w punkcie 17 rozszerza pierwotne MVP. Zapisy o wyłącznie ustnej komunikacji i braku historii dotyczą gry bez AI.
1. Cel
Dodanie nowego trybu gry Rewolwer (Revolver) do istniejącej aplikacji imprezowej. Należy wykorzystać istniejące mechanizmy zarządzania pokojami, drużynami, graczami, administratorem, generowaniem haseł przez AI oraz punktacją.

Rozgrywka odbywa się przede wszystkim ustnie. Aplikacja odpowiada za zarządzanie rolami, kolejnością graczy, wyświetlanie haseł i punktację.
2. Ogólne zasady
- Dwie drużyny: żółta i czerwona.
- Minimum 4 aktywnych graczy, po minimum 2 w każdej drużynie.
- Maksymalnie 20 graczy, zgodnie z obecnym limitem aplikacji.
- Drużyny nie muszą być równoliczne.
- W każdej drużynie jest zawsze dokładnie jeden zgadujący.
- Wszyscy pozostali gracze są podpowiadającymi.
- Obie drużyny odgadują to samo hasło.
- Podpowiedzi oraz odpowiedzi słyszą wszyscy uczestnicy.
- Administrator może uczestniczyć w rozgrywce lub pełnić wyłącznie funkcję prowadzącego.
3. Konfiguracja gry
Parametr	Wartość
Liczba haseł	Od 1 do 100, domyślnie 20. Zmieniana przyciskami −/+ albo wpisywana
Kategoria	Predefiniowana lub własna
Trudność	Łatwy, średni, trudny lub mieszany, domyślnie średni
Język haseł	Polski lub angielski, domyślnie polski
Udział administratora	Gra i prowadzi albo tylko prowadzi
Maksymalna liczba prób na drużynę	Od 1 do 20, domyślnie 5
Podgląd wygenerowanych haseł	Opcjonalny dla administratora
Limit czasu	Brak w MVP
Punkty za odgadnięcie hasła	1
Konfiguracja ma trzy kroki, tak jak w Taboo: rozgrywka, karty (kategoria, trudność, język) i podsumowanie.

Zasady gry są dostępne dla wszystkich graczy w lobby oraz podczas przygotowywania haseł, aż do rozpoczęcia gry.

Przed rozpoczęciem gry należy zweryfikować minimalną liczbę aktywnych graczy w każdej drużynie.

Administrator nieuczestniczący w rozgrywce nie jest uwzględniany w liczbie aktywnych graczy ani w rotacji.
4. Generowanie haseł przez AI
- Hasła jednowyrazowe.
- Hasła zgodne z wybraną kategorią.
- Brak powtórzeń w obrębie całego pokoju.
- Wszystkie hasła generowane przed rozpoczęciem gry.
- Administrator może opcjonalnie przejrzeć wygenerowane hasła.
- Nie generujemy dodatkowych haseł w trakcie rozgrywki.
- Należy wykorzystać istniejący mechanizm generowania haseł przez AI, jeśli pozwala na to jego architektura.
5. Role graczy
Zgadujący (Guesser)
- Nie zna aktualnego hasła.
- Słyszy podpowiedzi obu drużyn.
- Może udzielić jednej odpowiedzi podczas swojej kolejki.
- Pozostaje zgadującym aż do zakończenia aktualnego hasła.
Podpowiadający (Clue Giver)
- Ma dostęp do aktualnego hasła: przytrzymuje kartę na swoim telefonie, aby je odsłonić. Po puszczeniu karta znów jest zakryta.
- Podaje podpowiedź wyłącznie podczas swojej kolejki.
- Pozostali podpowiadający oczekują na swoją kolej.
Administrator (Admin)
- Zarządza przebiegiem rozgrywki.
- Weryfikuje poprawność odpowiedzi i podpowiedzi.
- Zarządza punktacją.
- Może jednocześnie pełnić rolę zgadującego lub podpowiadającego, jeżeli uczestniczy w grze.
6. Przebieg rozgrywki
1. Aplikacja wybiera po jednym zgadującym z każdej drużyny.
2. Aplikacja wybiera pierwszego podpowiadającego z drużyny rozpoczynającej.
3. Wszyscy podpowiadający dostają na telefon zakrytą kartę z aktualnym hasłem i odsłaniają ją przytrzymaniem.
4. Podpowiadający przekazuje ustnie jednowyrazową podpowiedź.
5. Zgadujący z jego drużyny udziela ustnie odpowiedzi.
6. Administrator oznacza odpowiedź jako poprawną lub błędną.
7. W przypadku poprawnej odpowiedzi drużyna otrzymuje punkt i następuje przejście do kolejnego hasła.
8. W przypadku błędnej odpowiedzi drużyna traci próbę, a kolejkę przejmuje drużyna przeciwna. Jeżeli przeciwnicy nie mają już prób, ta sama drużyna gra dalej z następnym podpowiadającym.
9. Rozgrywka trwa do odgadnięcia hasła, wyczerpania limitu prób obu drużyn lub pominięcia hasła przez administratora.
Przykład
Hasło: Wulkan
Drużyna	Podpowiadający	Podpowiedź	Odpowiedź	Wynik
🟡	Ania	Gorący	Piekarnik	❌
🔴	Ola	Góra	Szczyt	❌
🟡	Kuba	Erupcja	Wulkan	✅
Żółci otrzymują 1 punkt. Aplikacja przechodzi do następnego hasła.
7. Zasady podpowiadania
- Podpowiedź może składać się wyłącznie z jednego słowa.
- Nie można używać fragmentów hasła, jego odmian ani tłumaczeń.
- Nie można powtarzać wcześniejszych podpowiedzi dotyczących aktualnego hasła.
- Zgadujący ma tylko jedną próbę odpowiedzi podczas kolejki.
- Podpowiedzi oraz odpowiedzi nie są wprowadzane do aplikacji.
- Poprawność podpowiedzi i odpowiedzi jest oceniana przez administratora.
- Aplikacja nie wykorzystuje AI do weryfikacji odpowiedzi.
8. Mechanizm rotacji
Zgadujący
- Dokładnie jeden zgadujący w każdej drużynie.
- Zgadujący nie zmieniają się w trakcie odgadywania danego hasła.
- Po zakończeniu hasła następuje automatyczna rotacja zgadujących w obu drużynach.
- W drużynach o parzystej liczbie graczy kolejność przesuwa się o jedną osobę po każdym pełnym obiegu. Dzięki temu każdy odpowiada, choć drużyny zaczynają na zmianę. Na granicy obiegów ta sama osoba może zgadywać w dwóch hasłach z rzędu.
- Każdy aktywny gracz powinien mieć możliwość pełnienia roli zgadującego.
Podpowiadający
- Podpowiadający zmieniają się automatycznie przy każdej kolejnej kolejce danej drużyny.
- Kolejność podpowiadających jest ustalana niezależnie dla każdej drużyny.
- Kolejność nie resetuje się przy zmianie hasła.
- Aktualny zgadujący jest pomijany podczas wyboru podpowiadającego.
- Po wykorzystaniu wszystkich dostępnych podpowiadających kolejność rozpoczyna się ponownie.
Drużyna rozpoczynająca
Drużyny naprzemiennie rozpoczynają kolejne hasła, niezależnie od tego, która drużyna wygrała poprzednie hasło.
9. Punktacja
- Poprawne odgadnięcie hasła: +1 punkt dla drużyny.
- Błędna odpowiedź: brak punktów.
- Pominięcie hasła: brak punktów.
- Wyczerpanie limitu prób: brak punktów.
- Liczba wykorzystanych prób nie wpływa na wartość punktową hasła.
- Administrator może ręcznie zwiększać i zmniejszać punktację obu drużyn.
- Punkty zdobyte w pozostałych grach w ramach tego samego pokoju nie są resetowane.
10. Widok gracza
Gracz powinien widzieć:
- nazwę aktualnej gry,
- swoją drużynę,
- swoją rolę,
- zakrytą kartę z aktualnym hasłem, odsłanianą przytrzymaniem, jeżeli jest podpowiadającym,
- informację o aktualnie podpowiadającym,
- informację o aktualnie zgadującym,
- informację, której drużyny jest kolej,
- pozostałą liczbę prób dla obu drużyn,
- numer aktualnego hasła i całkowitą liczbę haseł,
- kategorię,
- wynik bieżącej gry oraz łączny wynik pokoju.

Blok kolejki ma kolor aktywnej drużyny. Jest w całości wypełniony tylko u osoby, która ma teraz podpowiadać lub odpowiadać.
Przykładowe komunikaty
- „Zgadujesz” lub „Podpowiadasz” przy nazwie własnej drużyny.
- „Twoja kolej na podpowiedź!”
- „Twoja kolej na odpowiedź!”
- „Kolej drużyny: Czerwoni”.
- „Kuba → Bartek” (kto podpowiada → kto zgaduje).
- „Potem: Ola → Magda” (następna kolejka po błędnej odpowiedzi).
Poza odsłanianiem własnej karty gracze nie wykonują w aplikacji żadnych akcji związanych z przebiegiem rozgrywki.
11. Widok administratora
Administrator posiada dodatkowe akcje:
Akcja	Zachowanie
Odgadnięto	Przyznanie punktu aktywnej drużynie i przejście do kolejnego hasła
Błędna odpowiedź	Wykorzystanie jednej próby i przekazanie kolejki. Zgadujący i hasło się nie zmieniają
Pomiń hasło	Przejście do kolejnego hasła bez punktów. Wymaga przytrzymania przez 1 sekundę
Pomiń gracza	Podpowiada kolejna osoba z tej samej drużyny, bez utraty próby. Niedostępne po zapisaniu podpowiedzi, przy podpowiedzi AI i w drużynie dwuosobowej. Pominięcie osoby online wymaga potwierdzenia. Nieobecnego zgadującego nie można zastąpić, bo reszta drużyny zna hasło: służy do tego „Pomiń hasło”
Pokaż hasło	Opcjonalne ujawnienie aktualnego hasła administratorowi, który tylko prowadzi
+1 / −1 punkt	Ręczna korekta punktacji wybranej drużyny w sekcji „Korekta punktów”, dostępna podczas gry
Zakończ grę	Przejście do podsumowania po potwierdzeniu. Dostępne w ustawieniach pokoju
Jeżeli administrator jest aktywnym zgadującym, hasło pozostaje ukryte również dla niego i nie może go ujawnić.

Decyzji administratora nie można cofnąć. Ręcznie można poprawić tylko punkty.
12. Zakończenie gry
Gra kończy się, gdy:
- wszystkie wygenerowane hasła zostały wykorzystane,
- administrator ręcznie zakończył rozgrywkę.
Po zakończeniu należy wykorzystać istniejący widok Game Summary i zachować zdobytą punktację w ramach pokoju.
13. Bezpieczeństwo i synchronizacja
- Backend jest źródłem prawdy o stanie gry.
- Stan gry przechowywany jest w Redisie, zgodnie z istniejącą architekturą.
- Wszystkie urządzenia powinny otrzymywać aktualny stan rozgrywki.
- Hasło nie może być przesyłane do klienta zgadującego — samo ukrycie go w UI jest niewystarczające.
- Akcje związane z przebiegiem gry może wykonywać wyłącznie administrator.
- Ponowne połączenie gracza nie powinno powodować utraty jego roli ani zmiany kolejności.
- Należy zabezpieczyć akcję przyznania punktu przed przypadkowym wielokrotnym wykonaniem.
14. Testy jednostkowe
Minimalny zakres najważniejszych przypadków:
- Walidacja minimalnej liczby graczy.
- Przypisanie dokładnie jednego zgadującego do każdej drużyny.
- Rotacja zgadujących po zakończeniu hasła.
- Rotacja podpowiadających z pominięciem zgadującego.
- Obsługa nierównolicznych drużyn.
- Naprzemienne kolejki drużyn.
- Wyczerpanie limitu prób.
- Przyznawanie punktów.
- Pominięcie hasła.
- Zakończenie gry po wykorzystaniu wszystkich haseł.
- Ukrywanie hasła przed zgadującymi.
Nie implementujemy testów integracyjnych na etapie MVP.
15. Poza zakresem MVP
- Timer.
- Wprowadzanie podpowiedzi i odpowiedzi do aplikacji.
- Automatyczna weryfikacja odpowiedzi przez AI.
- Historia poszczególnych podpowiedzi i odpowiedzi.
- Indywidualna punktacja graczy.
- Zmienna punktacja zależna od liczby prób.
- Dodatkowe generowanie haseł podczas gry.
- Trwały zapis historii rozgrywek w bazie danych.
16. Wytyczne implementacyjne
- Zachować spójność wizualną z istniejącymi trybami gry.
- Projektować przede wszystkim pod urządzenia mobilne.
- Maksymalnie wykorzystać istniejące komponenty i mechanizmy.
- Nie duplikować logiki zarządzania pokojami, drużynami i punktacją.
- Nie wprowadzać zbędnych zmian architektonicznych ani funkcjonalności wykraczających poza MVP.
- Nie zmieniać zasad pozostałych trybów gry.

17. Opcjonalny gracz AI — komunikacja tekstowa
- W konfiguracji można dodać jednego gracza AI do Żółtych lub Czerwonych. Domyślnie gra pozostaje bez AI.
- AI zajmuje zwykłe miejsce w drużynie i rotuje pomiędzy podpowiadaniem a zgadywaniem. Minimum 4 i maksimum 20 uczestników obejmuje AI; w jego drużynie musi być też człowiek.
- AI istnieje tylko w tej grze. Nie ma sesji, uprawnień administratora ani udziału w innych grach.
- W wariancie z AI każda kolejka obejmuje zapis jednej podpowiedzi, zapis jednej odpowiedzi i ocenę prowadzącego. Wpisy obu drużyn są widoczne dla wszystkich na ekranach i stanowią historię bieżącego hasła.
- Bieżący gracz wpisuje swoją wypowiedź; prowadzący może wpisać ją za niego. Zapisanej wypowiedzi nie można zmienić. Podpowiedź ma jedno słowo, wypowiedź od 1 do 100 znaków. Wielkość liter nie ma znaczenia.
- Prowadzący uruchamia wypowiedź AI przyciskiem. AI odpowiada wyłącznie tekstem, tylko podczas swojej kolejki.
- AI podpowiadające dostaje bieżące hasło i publiczną historię. AI zgadujące dostaje wyłącznie publiczną historię bieżącego hasła, swoją drużynę, rolę i język. Nie dostaje hasła ani talii. Każde zapytanie ma nowy kontekst.
- Ocenę poprawności odpowiedzi i naruszeń zasad zachowuje prowadzący. Przed oceną musi być zapisana podpowiedź i odpowiedź. Pominięcie hasła i zakończenie gry są dostępne także podczas oczekiwania na AI.
- Błąd AI pozwala ponowić próbę lub pominąć hasło. Spóźniona odpowiedź nie może zostać dopisana po zmianie hasła, zakończeniu gry ani zastąpieniu zapytania.
- Po zmianie hasła historia tekstowa jest czyszczona. Odświeżenie strony zachowuje bieżącą historię i role.
- Bez mikrofonu, syntezy mowy i automatycznego sędziowania.

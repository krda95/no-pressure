# Feature: Spy Game – MVP

## 1. Cel

Dodanie nowej gry „Spy” (Szpieg) do istniejącej aplikacji multiplayer, z wykorzystaniem obecnego systemu pokojów, drużyn, administratora oraz punktacji.

Gra polega na zdemaskowaniu szpiegów, którzy nie znają wylosowanej lokalizacji i muszą udawać, że ją znają, jednocześnie próbując ją odgadnąć na podstawie odpowiedzi pozostałych graczy.

**Główne założenie: rozgrywka odbywa się w rzeczywistości, a aplikacja pełni jedynie funkcję prywatnych kart graczy, tablicy wyników i narzędzia administracyjnego. Minimalizujemy interakcje graczy z telefonami oraz złożoność implementacji.**

## 2. Ogólne zasady

- Od 4 do 20 aktywnych graczy.
- Dwie drużyny: żółta i czerwona.
- Wszyscy aktywni gracze uczestniczą w rozgrywce jednocześnie.
- Gra składa się z konfigurowalnej liczby rund.
- Brak limitu czasu rundy.
- Brak limitu pytań.
- Punkty kumulują się pomiędzy rundami.
- Gracze wyeliminowani z rundy automatycznie wracają do gry w kolejnej rundzie.
- Wszystkie pytania, odpowiedzi, wskazania szpiegów oraz próby odgadnięcia lokalizacji odbywają się ustnie.

## 3. Konfiguracja gry

Administrator przed rozpoczęciem gry konfiguruje:

- Number of Rounds – liczba rund.
- Number of Spies – Yellow Team – liczba szpiegów w żółtej drużynie.
- Number of Spies – Red Team – liczba szpiegów w czerwonej drużynie.
- Admin Participation – udział administratora jako gracza lub wyłącznie moderatora.

Domyślnie jeden szpieg na drużynę.

Każda drużyna musi posiadać przynajmniej jednego zwykłego gracza. Konfiguracja musi uwzględniać liczbę aktywnych zawodników w każdej drużynie.

Administrator, który nie uczestniczy w grze, nie jest uwzględniany w liczbie aktywnych graczy ani podczas losowania ról.

## 4. Role graczy

### Regular Player

- Otrzymuje prywatną kartę z wylosowaną lokalizacją.
- Zna lokalizację, ale nie zna tożsamości szpiegów.
- Odpowiada ustnie na pytania administratora.
- Próbuje udowodnić, że zna lokalizację, jednocześnie nie zdradzając zbyt wielu szczegółów.
- Może wskazać dowolnego innego aktywnego gracza jako szpiega.

### Spy

- Otrzymuje prywatną kartę z informacją „You are a Spy”.
- Nie zna wylosowanej lokalizacji.
- Nie zna tożsamości pozostałych szpiegów, również ze swojej drużyny.
- Odpowiada na pytania tak samo jak pozostali gracze.
- Próbuje nie wzbudzać podejrzeń.
- Może w dowolnym momencie spróbować odgadnąć lokalizację.
- Może wskazywać innych graczy jako szpiegów.
- Zdobywa punkty dla swojej drużyny.

Szpieg nie jest przeciwnikiem własnej drużyny.

## 5. Administrator

### Playing Admin

- Jest pełnoprawnym uczestnikiem rozgrywki.
- Może zostać wylosowany jako szpieg.
- Otrzymuje prywatną kartę zgodnie z przydzieloną rolą.
- Nie ma dostępu do ukrytych informacji o innych graczach.
- Prowadzi rozgrywkę i zadaje pytania.
- Może zdobywać punkty dla swojej drużyny.
- Posiada dodatkowy panel administracyjny.

### Non-playing Admin

- Nie uczestniczy w rozgrywce jako zawodnik.
- Nie otrzymuje roli.
- Nie zdobywa punktów.
- Wyłącznie moderuje rozgrywkę i zarządza jej stanem.

### Uprawnienia administratora

Niezależnie od trybu uczestnictwa administrator może:

- Dodawać i odejmować punkty obu drużynom.
- Eliminować zawodników z aktualnej rundy.
- Przywracać wyeliminowanych zawodników w przypadku pomyłki.
- Korzystać z wygenerowanych pytań.
- Zadawać własne pytania ustnie.
- Zakończyć aktualną rundę.
- Rozpocząć kolejną rundę.

## 6. Generowanie lokalizacji i pytań

### Lokalizacje

Przed rozpoczęciem gry AI generuje pulę unikalnych lokalizacji odpowiadającą skonfigurowanej liczbie rund.

Przykładowe lokalizacje:

- Airport
- Hospital
- Swimming Pool
- Restaurant
- Prison
- Casino
- Museum
- Train Station

Lokalizacje nie mogą się powtarzać w ramach jednej gry.

Należy wykorzystać istniejący mechanizm generowania treści przez AI, jeśli jest dostępny.

### Pytania

Przed rozpoczęciem gry AI generuje jednorazowo 20 uniwersalnych pytań naprowadzających.

Wymagania:

- Pytania są niezależne od konkretnych lokalizacji.
- Ta sama pula pytań jest dostępna przez wszystkie rundy.
- Nie generujemy dodatkowych pytań podczas gry.
- Administrator może dowolnie wybierać, pomijać lub powtarzać pytania.
- Administrator może zadawać własne pytania, bez wpisywania ich do aplikacji.
- Nie zapisujemy informacji o wykorzystanych pytaniach.
- Nie synchronizujemy aktualnego pytania z urządzeniami graczy.
- Wykorzystanie wszystkich pytań nie kończy rundy.
- Pytania nie mogą zdradzać lokalizacji administratorowi, jeżeli jest szpiegiem.

Przykłady:

- Do people work in this place?
- How often do you visit this place?
- Is it usually crowded?
- Would you take a child there?
- What would you normally wear there?
- Can you spend an entire day there?
- Is it expensive to visit this place?
- What sounds can you hear there?

## 7. Rozpoczęcie rundy

Po rozpoczęciu każdej rundy backend:

1. Wybiera kolejną lokalizację z wygenerowanej puli.
2. Losuje skonfigurowaną liczbę szpiegów w każdej drużynie.
3. Przydziela pozostałym graczom rolę Regular Player.
4. Przywraca wszystkich zawodników wyeliminowanych w poprzedniej rundzie.
5. Udostępnia każdemu graczowi jego prywatną kartę.
6. Rozpoczyna rundę.

Role są losowane ponownie przed każdą rundą.

Punktacja drużyn nie jest resetowana.

## 8. Przebieg rozgrywki

- Administrator zadaje pytania naprowadzające.
- Gracze odpowiadają ustnie, naprzemiennie z obu drużyn.
- Kolejność odpowiedzi ustalana jest przez uczestników lub administratora poza aplikacją.
- Aplikacja nie przechowuje kolejności odpowiadania.
- Aplikacja nie rejestruje pytań ani odpowiedzi.
- Nie ma timera ani limitu pytań.
- Wyeliminowani zawodnicy nie uczestniczą dalej w aktualnej rundzie.

## 9. Wskazanie szpiega

Każdy aktywny gracz może w dowolnym momencie ustnie wskazać innego zawodnika jako szpiega.

Zasady:

- Można wskazać zawodnika własnej lub przeciwnej drużyny.
- Szpieg również może wskazać innego szpiega.
- Nie można wskazać samego siebie.
- Nie można wskazać wyeliminowanego zawodnika.

### Prawidłowe wskazanie

- Drużyna zgadującego otrzymuje 2 punkty.
- Wskazany szpieg ujawnia swoją rolę.
- Administrator przyznaje punkty odpowiedniej drużynie i eliminuje szpiega.

### Błędne wskazanie

- Drużyna zgadującego traci 1 punkt.
- Administrator odejmuje punkt odpowiedniej drużynie.
- Zgadujący nie odpada.
- Wskazany zawodnik pozostaje w grze.

Weryfikacja odbywa się ustnie pomiędzy uczestnikami.

Aplikacja nie posiada mechanizmu wskazywania szpiega przez graczy ani automatycznego rozstrzygania oskarżeń.

## 10. Odgadnięcie lokalizacji

Każdy aktywny szpieg może w dowolnym momencie ustnie spróbować odgadnąć lokalizację.

### Prawidłowa odpowiedź

- Drużyna szpiega otrzymuje 3 punkty.
- Administrator przyznaje punkty.
- Runda natychmiast się kończy, niezależnie od liczby pozostałych szpiegów.

### Błędna odpowiedź

- Drużyna szpiega traci 1 punkt.
- Administrator odejmuje punkt.
- Szpieg zostaje wyeliminowany.
- Gra trwa dalej, jeżeli pozostają inni aktywni szpiedzy.

Poprawność odpowiedzi potwierdzają uczestnicy znający lokalizację.

Nie implementujemy wpisywania odpowiedzi, automatycznej weryfikacji ani mechanizmu dopasowywania nazw lokalizacji.

## 11. Punktacja

| Zdarzenie | Punkty |
|---|---:|
| Prawidłowe wskazanie szpiega | +2 |
| Błędne wskazanie szpiega | −1 |
| Prawidłowe odgadnięcie lokalizacji | +3 |
| Błędne odgadnięcie lokalizacji | −1 |
| Przetrwanie rundy | 0 |
| Ręczne zakończenie rundy | 0 |

Punkty zawsze trafiają do drużyny gracza wykonującego daną akcję, niezależnie od przynależności drużynowej wskazanego zawodnika.

Punktacja zarządzana jest ręcznie przez administratora.

Backend nie musi znać powodu przyznania lub odjęcia punktów.

Panel powinien umożliwiać również skorygowanie błędnie przyznanej punktacji.

## 12. Zakończenie rundy

Runda kończy się, gdy:

- Dowolny szpieg prawidłowo odgadnie lokalizację.
- Wszyscy szpiedzy zostaną wyeliminowani.
- Administrator zdecyduje o wcześniejszym zakończeniu rundy.

Ponieważ rozgrywka odbywa się ustnie, administrator odpowiada za zakończenie rundy za pomocą przycisku End Round.

Po zakończeniu rundy aplikacja przechodzi do Round Summary.

Nie należy implementować osobnego mechanizmu automatycznej weryfikacji warunków zakończenia rundy w MVP.

## 13. UI – Player View

Widok gracza powinien zawierać wyłącznie:

- Nazwę lub kolor drużyny.
- Aktualną rundę.
- Aktualną punktację obu drużyn.
- Prywatną kartę z lokalizacją lub informacją „You are a Spy”.
- Status uczestnictwa w rundzie.

Gracze nie posiadają żadnych przycisków związanych z przebiegiem rozgrywki.

### Eliminated Player View

Po wyeliminowaniu zawodnik widzi:

- Informację „You have been eliminated”.
- Aktualną punktację drużyn.
- Informację o oczekiwaniu na następną rundę.

Wyeliminowanie zawodnika nie oznacza usunięcia go z pokoju ani zmiany jego drużyny.

## 14. UI – Admin Panel

### Scoreboard

Dla każdej drużyny:

- Aktualna liczba punktów.
- Przycisk −1.
- Przycisk +2.
- Przycisk +3.
- Możliwość korekty punktacji.

### Players

Lista uczestników zawierająca:

- Nickname.
- Kolor drużyny.
- Status Active / Eliminated.
- Przycisk Eliminate dla aktywnych graczy.
- Przycisk Restore dla wyeliminowanych graczy.

Lista nie może ujawniać ukrytych ról podczas rundy.

### Suggested Questions

- Zwijana sekcja zawierająca 20 wygenerowanych pytań.
- Pytania wyświetlane jako zwykła lista.
- Brak przycisku generowania dodatkowych pytań.
- Brak mechanizmu oznaczania pytań jako wykorzystane.

### Round Controls

- End Round.
- Next Round – dostępny po zakończeniu aktualnej rundy.

Jeżeli administrator uczestniczy w grze, jego prywatna karta powinna być dostępna razem z panelem administracyjnym.

## 15. Round Summary

Po każdej rundzie wyświetlamy wszystkim uczestnikom:

- Wylosowaną lokalizację.
- Listę graczy z ujawnionymi rolami.
- Informację, którzy zawodnicy zostali wyeliminowani.
- Punkty zdobyte lub stracone przez każdą drużynę w aktualnej rundzie.
- Aktualną łączną punktację drużyn.

Administrator może rozpocząć kolejną rundę.

Nie zapisujemy szczegółowego przebiegu rundy ani powodów przyznania poszczególnych punktów.

## 16. Game Summary

Po zakończeniu ostatniej rundy wyświetlamy:

- Zwycięską drużynę lub informację o remisie.
- Końcową punktację obu drużyn.
- Liczbę rozegranych rund.

Należy wykorzystać istniejące komponenty Game Summary w możliwie największym zakresie.

Nie implementujemy szczegółowych statystyk oskarżeń, trafień ani błędnych odpowiedzi.

## 17. Backend i architektura

Należy wykorzystać istniejącą architekturę aplikacji oraz Redis.

Backend odpowiada za:

- Konfigurację gry.
- Wygenerowanie i przechowywanie puli lokalizacji oraz pytań.
- Losowanie ról.
- Przechowywanie aktualnego stanu gry.
- Przechowywanie punktacji drużyn.
- Zarządzanie aktywnością zawodników.
- Zarządzanie rundami.
- Synchronizację stanu pomiędzy urządzeniami.
- Udostępnianie podsumowania rundy i gry.

Przykładowe akcje administracyjne:

- Start Game
- Adjust Team Score
- Eliminate Player
- Restore Player
- End Round
- Next Round

Nazewnictwo endpointów i struktury danych należy dostosować do istniejącej architektury projektu.

### Bezpieczeństwo i walidacja

- Backend jest jedynym źródłem prawdy o stanie gry.
- Wyłącznie administrator może modyfikować punktację i statusy graczy oraz zarządzać rundami.
- Lokalizacja nie może być przesyłana do klienta szpiega przed zakończeniem rundy.
- Pełna lista ról nie może być wysyłana do klientów podczas aktywnej rundy.
- Pełna pula przyszłych lokalizacji pozostaje po stronie backendu.
- Playing Admin nie może otrzymywać dodatkowych informacji o ukrytych rolach ani aktualnej lokalizacji, jeśli jest szpiegiem.
- Ponowne połączenie gracza nie może zmieniać jego roli, punktacji ani statusu.
- Aktualizacje punktacji i statusów powinny być atomowe.
- Należy wykorzystać istniejący mechanizm wygasania nieaktywnych pokojów.

## 18. Testy

Ograniczamy zakres testów do najważniejszych unit testów.

Scenariusze:

- Walidacja konfiguracji liczby szpiegów.
- Prawidłowe losowanie ról w obu drużynach.
- Wykluczenie non-playing admina z losowania.
- Ukrywanie lokalizacji przed szpiegami.
- Ukrywanie ról przed uczestnikami.
- Dodawanie i odejmowanie punktów.
- Eliminowanie i przywracanie zawodników.
- Walidacja uprawnień administratora.
- Zakończenie rundy.
- Przywracanie zawodników w kolejnej rundzie.
- Zachowanie punktacji pomiędzy rundami.
- Zakończenie gry po ostatniej rundzie.

Nie implementujemy dodatkowych testów integracyjnych w ramach MVP.

## 19. Out of Scope – MVP

- Wskazywanie szpiegów za pomocą aplikacji.
- Wpisywanie lokalizacji przez graczy.
- Automatyczne rozstrzyganie oskarżeń.
- Automatyczna weryfikacja odpowiedzi.
- Komunikaty o poszczególnych oskarżeniach.
- Historia zdarzeń w rundzie.
- Liczniki prób wskazania.
- Zapisywanie pytań i odpowiedzi.
- Generowanie dodatkowych pytań w trakcie gry.
- Synchronizacja kolejności odpowiadania.
- Timer.
- Chat.
- Komunikacja głosowa.
- Głosowanie grupowe.
- Dodatkowe role specjalne.
- Punkty indywidualne.
- Zaawansowane statystyki.
- Trwała historia rozegranych gier.

## 20. Implementation Guidelines

Przed rozpoczęciem implementacji należy przeanalizować istniejącą architekturę aplikacji i maksymalnie wykorzystać dostępne mechanizmy oraz komponenty.

W szczególności:

- Lobby i pokoje.
- Drużyny.
- Administrator.
- Punktacja.
- Generowanie treści przez AI.
- Zarządzanie stanem gry.
- Round Summary.
- Game Summary.

Nie należy modyfikować zasad działania pozostałych gier.

Priorytetem jest prostota implementacji oraz naturalna rozgrywka towarzyska, bez konieczności ciągłego korzystania z telefonu przez uczestników.
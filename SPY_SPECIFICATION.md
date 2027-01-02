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
- Number of Spies – łączna liczba szpiegów, losowanych spośród wszystkich uczestników.
- Admin Participation – udział administratora jako gracza lub wyłącznie moderatora.

Domyślnie jeden szpieg w całej grze.

Liczba szpiegów wynosi od 1 do liczby aktywnych uczestników. Każda drużyna musi mieć gracza, ale może składać się wyłącznie ze szpiegów. Dozwolona jest świadoma konfiguracja, w której wszyscy uczestnicy są szpiegami (np. 6 szpiegów przy 3 na 3).

Administrator, który nie uczestniczy w grze, nie jest uwzględniany w liczbie aktywnych graczy ani podczas losowania ról.

## 4. Role graczy

### Regular Player

- Otrzymuje prywatną kartę z wylosowaną lokalizacją.
- Zna lokalizację, ale nie zna tożsamości szpiegów.
- Odpowiada ustnie na pytania aktualnego pytającego.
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
- Domyślnie zna wyłącznie własną kartę. Może świadomie podejrzeć role i miejsce.
- Prowadzi rozgrywkę; zadaje pytania zgodnie z kolejką jak pozostali gracze.
- Może zdobywać punkty dla swojej drużyny.
- Posiada dodatkowy panel administracyjny.

### Non-playing Admin

- Nie uczestniczy w rozgrywce jako zawodnik.
- Nie otrzymuje roli.
- Nie zdobywa punktów.
- Moderuje rozgrywkę, zarządza jej stanem i jako jedyny zadaje pytania.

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

Przed rozpoczęciem gry AI przygotowuje osobny zestaw 10 pytań na każde hasło.

- Pytania powstają bez znajomości lokalizacji i nie zdradzają miejsca.
- Zestawy zawierają pytania proste oraz konkretniejsze, wymagające wyliczenia lub uzasadnienia, np. „Wymień trzy charakterystyczne cechy tego miejsca” i „Podaj dwa dźwięki kojarzące się z tym miejscem”.
- Pytania nie powtarzają się między rundami jednej gry. Backend odrzuca duplikaty tekstowe; zróżnicowanie treści zapewnia instrukcja generowania.
- Zestaw pozostaje taki sam przez rundę, także po ponownym połączeniu.
- Propozycje widzą administrator oraz aktualny pytający. Mogą korzystać z nich dowolnie lub zadawać własne pytania ustnie.
- „Następny pytający” przesuwa kolejkę pytających; nie wybiera pytania z listy ani odpowiadającego.
- Nie generujemy treści podczas rundy. Wykorzystanie listy nie kończy rundy.
- Nie zapisujemy treści wypowiedzianych pytań ani odpowiedzi.

## 7. Rozpoczęcie rundy

Po rozpoczęciu każdej rundy backend:

1. Wybiera kolejną lokalizację z wygenerowanej puli.
2. Losuje skonfigurowaną łączną liczbę szpiegów spośród uczestników, którzy nie opuścili pokoju, bez podziału na drużyny. Jeśli zostało ich mniej niż ustawionych szpiegów, liczba szpiegów spada do liczby obecnych. Chwilowa utrata połączenia nie wyklucza z losowania.
3. Przydziela pozostałym graczom rolę Regular Player.
4. Przywraca wszystkich zawodników wyeliminowanych w poprzedniej rundzie.
5. Udostępnia każdemu graczowi jego prywatną kartę.
6. Ukrywa podgląd administratora i rozpoczyna rundę z następnym pytającym.

Role są losowane ponownie przed każdą rundą.

Punktacja drużyn nie jest resetowana.

## 8. Przebieg rozgrywki

- W trybie „Gram i prowadzę” drużyny pytają naprzemiennie. Każda ma osobną, ustaloną na początku gry kolejkę osób.
- W drużynie każdy uprawniony gracz pyta przed ponownym obiegiem. Mniejsza drużyna rozpoczyna swój kolejny obieg niezależnie od większej.
- Kolejka trwa między hasłami, bez resetu do administratora. Role szpiegów nie wpływają na kolejność pytania.
- Wyeliminowane osoby i te, które opuściły pokój, są pomijane. Przywrócenie omyłkowo wyeliminowanego pytającego oddaje mu kolej, dopóki nie padło następne pytanie. Jeżeli cała drużyna odpadła, pyta druga. Jeżeli odpadli wszyscy, aplikacja pokazuje brak aktywnego pytającego; administrator nadal może zakończyć rundę lub przywrócić gracza.
- W trybie „Tylko prowadzę” pytania zadaje wyłącznie administrator, więc przycisk „Następny pytający” jest ukryty.
- Pytający sam wybiera ustnie odpowiadającego; nie może pytać siebie. Aplikacja nie wybiera ani nie przechowuje odpowiadającego.
- Po odpowiedzi aktualny pytający lub administrator naciska „Następny pytający”. Równoczesne kliknięcia przesuwają kolejkę tylko raz.
- Nie ma timera ani limitu pytań. Rozmowa odbywa się na głos.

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

Aktualny pytający widzi 10 propozycji i przycisk „Następny pytający”. Pozostali widzą informację, kto pyta.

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

Lista domyślnie nie ujawnia ról. Osobny przycisk „Podejrzyj role i miejsce” pobiera i odsłania sekrety tylko administratorowi. Grający administrator musi potwierdzić podgląd. Może je ponownie ukryć. Nowa runda i przekazanie administracji nie przenoszą uprawnienia podglądu.

### Suggested Questions

- Zwijana sekcja zawierająca 10 pytań bieżącej rundy.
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
- Lokalizacja i role innych uczestników nie są przesyłane do klienta szpiega podczas rundy, poza świadomie uruchomionym podglądem administratora.
- Pełna pula przyszłych lokalizacji pozostaje po stronie backendu.
- Podgląd administratora wymaga osobnej akcji; domyślny stan nie zawiera sekretów poza własną kartą.
- Ponowne połączenie gracza nie może zmieniać jego roli, punktacji ani statusu.
- Aktualizacje punktacji i statusów powinny być atomowe.
- Należy wykorzystać istniejący mechanizm wygasania nieaktywnych pokojów.

## 18. Testy

Ograniczamy zakres testów do najważniejszych unit testów.

Scenariusze:

- Walidacja konfiguracji liczby szpiegów.
- Globalne losowanie ról, także wariant, w którym wszyscy są szpiegami.
- Rotacja osób i drużyn, nierówne zespoły, eliminacje i kontynuacja między hasłami.
- Uprawnienia pytającego i administratora oraz odrzucanie powtórzonych kliknięć.
- Osobne zestawy 10 pytań i zachowanie ich po ponownym połączeniu.
- Jawny podgląd administratora, jego ukrywanie, reset i przekazanie administracji.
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
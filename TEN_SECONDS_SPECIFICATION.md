# 10 sekund — refinement MVP

Status: zakres uzgodniony i zaimplementowany 2026-12-30. Weryfikacja z żywym AI i na osobnych telefonach pozostaje do wykonania.

## Cel i zasady

Gra drużynowa polegająca na ustnym wymienieniu jak największej liczby odpowiedzi pasujących do pytania, np. „Wymień wszystkie łaciate rzeczy”. Aplikacja wyświetla pytanie, odlicza czas i pozwala administratorowi naliczać punkty. Poprawność odpowiedzi ocenia administrator.

- Dwie istniejące drużyny, Żółci i Czerwoni, grają naprzemiennie.
- Kolejni zawodnicy rotują wewnątrz swoich drużyn, zgodnie z istniejącym mechanizmem kolejności tur.
- Jedna runda obejmuje jedną turę każdej drużyny.
- Administrator może grać w drużynie albo prowadzić jako neutralny gospodarz. Neutralny administrator nie uczestniczy w rotacji.
- Administrator grający podczas własnej tury sam nalicza punkty; pozostali uczestnicy ustnie pilnują poprawności odpowiedzi.
- Punkty zdobywa drużyna odpowiadającego. Nie ma punktacji indywidualnej.

## Konfiguracja

- Liczba rund.
- Czas tury: konfigurowalny, domyślnie 10 sekund, wspólny dla całej gry.
- Kategoria pytań.
- Trudność.
- Język pytań.

Wykorzystać istniejące ustawienia aplikacji, gdzie mają zastosowanie. Nazwa gry „10 sekund” pozostaje niezależna od wybranego czasu tury.

## Przebieg tury

1. Ekran gotowości pokazuje odpowiadającego i jego drużynę. Pytanie jest ukryte.
2. Odpowiadający lub administrator uruchamia turę przy użyciu istniejącego mechanizmu startu.
3. Pytanie zostaje ujawnione wszystkim uczestnikom równocześnie ze startem odliczania.
4. Zawodnik odpowiada ustnie. Jedno pytanie obowiązuje przez całą turę.
5. Administrator przyznaje punkty dużym przyciskiem „+1”. Wszyscy widzą pytanie, pozostały czas oraz aktualny wynik tury.
6. Upływ czasu automatycznie kończy turę i zamyka naliczanie punktów w widoku aktywnej tury.
7. Podsumowanie pokazuje pytanie, zawodnika i wynik tury. Administrator może skorygować wynik przyciskami „−1” i „+1”.
8. Administrator zatwierdza wynik. Zatwierdzenie zamyka możliwość korekty tej tury; nie można wracać do wcześniejszych zatwierdzonych tur.
9. Rozpoczyna się przygotowanie tury przeciwnej drużyny, z kolejną osobą z jej kolejki.
10. Po ostatniej turze wykorzystujemy istniejące podsumowanie gry i łączną punktację pokoju.

## Punktacja

- Każda poprawna, zaliczona odpowiedź: +1 punkt.
- Powtórzenie tej samej odpowiedzi w danej turze: 0 punktów.
- Błędna odpowiedź: 0 punktów, bez kary.
- Wynik tury nie może spaść poniżej zera.
- Korekta jest dostępna wyłącznie w podsumowaniu właśnie zakończonej tury, przed jej zatwierdzeniem.
- Zatwierdzanie nie może ponownie doliczać punktów już widocznych w wyniku.

## Pytania AI

- AI generuje pulę pytań przed rozpoczęciem gry; pytania są z niej losowane bez powtórzeń w ramach gry.
- Każda tura otrzymuje jedno nowe pytanie.
- Pytania są krótkie, różnorodne i umożliwiają podanie wielu odpowiedzi, np. „Wymień rzeczy, które mają koła”.
- Generowanie uwzględnia skonfigurowaną kategorię, trudność i język.
- Przyszłe pytania pozostają ukryte przed uczestnikami do rozpoczęcia odpowiedniej tury.

## Wspólne mechanizmy aplikacji

Wykorzystać istniejące pokoje, drużyny, administratora, kolejność zawodników, generowanie AI, synchronizację, podsumowania i kumulację wyników. Zachować istniejące zasady pauzy, wznowienia i ponownego połączenia, gdzie mają zastosowanie. Backend jest źródłem prawdy o czasie, stanie tury i punktach. Tylko administrator może naliczać i korygować punkty. Powtórzona transmisja tej samej akcji nie może doliczyć punktu ponownie, natomiast kolejne świadome kliknięcia „+1” muszą być obsługiwane.

Nie zmieniać zasad pozostałych gier.

## Poza zakresem MVP

- Nagrywanie głosu i rozpoznawanie mowy.
- Wpisywanie lub przechowywanie poszczególnych odpowiedzi.
- Automatyczna ocena odpowiedzi przez AI.
- Korekty wcześniejszych zatwierdzonych tur.
- Indywidualne rankingi i dodatkowe statystyki.

## Szczegóły implementacji

Zastosowano istniejące limity aplikacji: 1–20 rund i 5–300 sekund na turę (limity maksymalne respektują konfigurację backendu). Pula zawiera po jednym pytaniu na każdą zaplanowaną turę, czyli dwukrotność liczby rund.

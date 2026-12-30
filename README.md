# No Pressure

**Imprezowe gry słowne na jeden wieczór, dwie drużyny i telefony, które już macie w kieszeni.**

Jedna osoba uruchamia grę na komputerze, reszta skanuje kod QR i gra w przeglądarce. Bez instalowania aplikacji i zakładania kont. Hasła wymyśla na bieżąco AI, więc talia się nie kończy.

![Ekran startowy, karta Taboo i karta szpiega na trzech telefonach](docs/screenshots/hero.jpg)

## W co można zagrać

| Gra | O co chodzi | Ile osób |
|---|---|---|
| **Taboo** | Opisz hasło, nie używając trzech zakazanych słów. | od 2, najlepiej 4+ |
| **10 sekund** | Wymień jak najwięcej odpowiedzi na pytanie w wyznaczonym czasie. | od 2, po 1 w drużynie |
| **Gra na P** | Opisz hasło, używając tylko słów na wybraną literę. | od 2, najlepiej 4+ |
| **Rewolwer** | Podpowiadaj jednym słowem. Drużyny na zmianę zgadują wspólne hasło. | od 4, po 2 w drużynie |
| **Szpieg** | Wszyscy znają miejsce, tylko szpiedzy udają. Znajdźcie ich. | od 4 |

W pokoju zmieści się do 20 osób. Punkty drużyn sumują się przez cały wieczór, także między różnymi grami.

### Taboo

Masz hasło, trzy zakazane słowa i uciekający czas. Drużyna zgaduje, a Ty zaliczasz kolejne karty.

<p>
  <img src="docs/screenshots/taboo-karta.png" width="30%" alt="Karta z hasłem Film i zakazanymi słowami: kamera, scena, aktor">
  <img src="docs/screenshots/taboo-zgadujacy.png" width="30%" alt="Ekran osoby zgadującej, bez hasła">
  <img src="docs/screenshots/taboo-podsumowanie.png" width="30%" alt="Podsumowanie tury z listą haseł i punktami">
</p>

- Zgadnięte hasło: **+1**. Pominięcie albo użycie zakazanego słowa: **−1**.
- Może zgadywać tylko Twoja drużyna albo wszyscy naraz, kto pierwszy.
- Po turze prowadzący może poprawić punkty, jeśli była kłótnia.

### Gra na P

<img src="docs/screenshots/gra-na-p.png" width="30%" align="right" alt="Karta z hasłem Słoń i poleceniem: opisuj słowami na P">

„Potężny, powolny, posiada…” Każde słowo opisu musi zaczynać się na **P** albo na inną literę, którą wybierzecie. Dotyczy to też spójników i przyimków.

- Zgadujący mówią, co chcą. Ograniczenie ma tylko osoba opisująca.
- Bez gestów, odgłosów i odmieniania hasła.
- Punkty liczy się tak jak w Taboo.

<br clear="both">

### 10 sekund

„Wymień wszystkie łaciate rzeczy”. Pytanie pojawia się wszystkim równocześnie ze startem odliczania, a wskazany gracz wymienia odpowiedzi na głos.

- Domyślnie masz **10 sekund**. Prowadzący może ustawić inny czas przed grą.
- Każda poprawna, różna odpowiedź to **+1 punkt** dla Twojej drużyny. Admin zalicza ją przyciskiem; błędy i powtórzenia nie dają punktów ani kar.
- Po turze admin może poprawić wynik przyciskami **−1 / +1**. Zatwierdzenie zamyka możliwość korekty.
- Drużyny grają naprzemiennie, a zawodnicy rotują. Jedna runda to po jednej turze obu drużyn.
- AI przygotowuje wszystkie pytania przed startem. Prowadzący może też grać — wtedy sam nalicza punkty podczas własnej tury.

### Rewolwer

W każdej drużynie jedna osoba zgaduje, a pozostali kolejno podpowiadają jednym słowem. Obie drużyny zgadują to samo hasło i słyszą wszystkie podpowiedzi. Po błędnej odpowiedzi kolej przechodzi do przeciwników.

- Odgadnięte hasło: **+1 punkt**. Błąd, pominięcie i wyczerpanie prób nie odejmują punktów.
- Domyślnie każda drużyna ma **5 prób** na hasło. Bez timera.
- Zgadujący i drużyna rozpoczynająca zmieniają się z kolejnymi hasłami, tak aby każdy miał swoją kolejkę. Kolejność podpowiadających biegnie dalej.
- Prowadzący ocenia odpowiedzi, może poprawiać wynik i grać razem z pozostałymi albo tylko prowadzić.
- Wszystkie hasła powstają przed startem. Zgadujący nie dostają hasła na telefon.
- Przy trzech osobach możecie dodać **jednego gracza AI** do wybranej drużyny w ustawieniach Rewolweru. AI na zmianę podpowiada i zgaduje. W tym wariancie wpisujecie podpowiedzi i odpowiedzi obu drużyn; wszyscy widzą je na ekranie. Prowadzący uruchamia wypowiedzi AI i ocenia odpowiedzi.

### Szpieg

Każdy dostaje tajną kartę. Większość widzi na niej to samo miejsce, a szpiedzy tylko informację, że są szpiegami. Zadawajcie sobie pytania i sprawdźcie, kto kręci.

<p>
  <img src="docs/screenshots/szpieg-zakryta.png" width="30%" alt="Zakryta karta gracza">
  <img src="docs/screenshots/szpieg-rola.png" width="30%" alt="Odsłonięta karta z napisem Jesteś szpiegiem">
  <img src="docs/screenshots/szpieg-podsumowanie.png" width="30%" alt="Podsumowanie rundy z ujawnionym miejscem i rolami">
</p>

- Kartę odsłaniasz, **przytrzymując ją palcem**. Pilnuj, kto patrzy.
- Trafne wskazanie szpiega: **+2**. Pudło: **−1**.
- Szpieg w każdej chwili może zgadywać miejsce. Trafi: **+3** i koniec rundy. Nie trafi: **−1** i odpada z rundy.
- Prowadzący ma pod ręką 20 pytań, gdy skończą się pomysły.

## Jak zacząć grać

1. **Utwórz pokój**, podaj pseudonim i wymyśl hasło pokoju.
2. **Zaproś graczy** kodem QR lub linkiem. Każdy wpisuje hasło i wybiera drużynę.
3. **Wybierzcie grę** albo zakręćcie kołem i niech los zdecyduje.

<p>
  <img src="docs/screenshots/zaproszenie.png" width="30%" alt="Kod QR z zaproszeniem do pokoju">
  <img src="docs/screenshots/druzyny.png" width="30%" alt="Lista graczy w drużynach Żółtych i Czerwonych">
  <img src="docs/screenshots/kolo-losowania.png" width="30%" alt="Koło losujące grę">
</p>

## Uruchomienie

Wystarczy jeden komputer (macOS lub Linux) w tej samej sieci Wi-Fi co telefony. Potrzebujesz:

- [Docker Desktop](https://www.docker.com/products/docker-desktop/), włączonego przed startem,
- [klucza API OpenAI](https://platform.openai.com/api-keys), bo to AI wymyśla hasła. Korzystanie z API jest płatne według cennika OpenAI.

```sh
git clone https://github.com/krda95/no-pressure.git
cd no-pressure
cp .env.example .env
```

Otwórz plik `.env`, wklej klucz po `OPENAI_API_KEY=` i uruchom:

```sh
./start.sh
```

Gra działa pod adresem **http://localhost:8080**. Zatrzymasz ją skrótem `Ctrl+C`.

## Gdy coś nie działa

- **Telefon nie otwiera linku.** Sprawdź, czy jest w tym samym Wi-Fi co komputer i czy zapora nie blokuje Dockera. Sieci dla gości często nie pozwalają urządzeniom się widzieć.
- **Zmieniliście sieć Wi-Fi.** Uruchom `./start.sh` ponownie, żeby odświeżyć adres w zaproszeniach.
- **Hasła się nie generują.** Sprawdź klucz w `.env` i środki na koncie OpenAI, uruchom grę ponownie i utwórz nowy pokój.
- **Ktoś odświeżył stronę.** Nic nie szkodzi, wróci do gry w tym samym miejscu.
- **Pokój zniknął.** Pokoje znikają po godzinie bez aktywności, a wyniki nie są zapisywane na stałe.

Gra jest przeznaczona do sieci domowej. Nie wystawiaj jej do publicznego internetu.

## Dla deweloperów

Konfiguracja, testy, architektura i szczegóły działania są w [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

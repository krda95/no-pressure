// Player-facing rules, shown in the lobby and until the first turn starts.
export const RULES = {
  ten_seconds: {
    intro: 'Wymień jak najwięcej odpowiedzi pasujących do pytania, zanim skończy się czas.',
    points: [
      'Pytanie widzą wszyscy od momentu rozpoczęcia odliczania. Odpowiada tylko ' +
        'wskazany gracz, bez podpowiedzi.',
      'Administrator klika +1 za każdą poprawną, różną odpowiedź. Błędy i powtórzenia ' +
        'nie dają punktów ani kar.',
      'Po turze administrator może poprawić wynik. Zatwierdzenie zamyka możliwość korekty.',
      'Drużyny grają na zmianę, a zawodnicy rotują. Jedna runda to po jednej turze obu drużyn.',
      'Czas ustala prowadzący przed grą, domyślnie 10 sekund. Grający administrator ' +
        'nalicza punkty również we własnej turze.',
    ],
  },
  taboo: {
    intro: 'Opisz hasło, nie używając trzech zakazanych słów. Masz na to ograniczony czas.',
    points: [
      'Jedna osoba opisuje, pozostali zgadują na głos. Hasło widzi osoba opisująca, a ' +
        'prowadzący może je podejrzeć.',
      'Nie używaj hasła, jego odmian ani zakazanych słów.',
      'Zgadnięte hasło: +1. Pominięcie albo naruszenie zasad: −1.',
    ],
  },
  letter: {
    intro:
      'Opisz hasło, używając wyłącznie słów na jedną literę, na przykład P. Masz na to ' +
      'ograniczony czas.',
    points: [
      'Literę wybiera prowadzący. Dotyczy każdego słowa, także spójników i przyimków.',
      'Zgadujący odpowiadają na głos, bez ograniczeń.',
      'Nie używaj hasła ani jego odmian. Bez gestów i odgłosów.',
      'Zgadnięte hasło: +1. Pominięcie albo naruszenie zasad: −1.',
    ],
  },
  spy: {
    intro: 'Wszyscy poza szpiegami znają to samo miejsce. Zadawajcie pytania i znajdźcie szpiegów.',
    points: [
      'Przytrzymaj swoją kartę, aby ją odsłonić. Uważaj, kto patrzy.',
      'Gdy administrator gra, pytający zmieniają się naprzemiennie między drużynami. ' +
        'Każdy w drużynie pyta raz przed powtórzeniem kolejki. Kolejka trwa między hasłami. ' +
        'Wyeliminowani i osoby, które opuściły pokój, są pomijani. Gdy administrator tylko prowadzi, wyłącznie on zadaje pytania.',
      'Pytający sam wybiera na głos, komu zadaje pytanie — nie może wybrać siebie. ' +
        'Może skorzystać z propozycji lub zadać własne pytanie. Odpowiadaj tak, żeby nie zdradzić miejsca.',
      'Gdy administrator gra, po odpowiedzi on lub pytający wybiera „Następny pytający”.',
      'Przy każdym haśle losujemy od nowa ustaloną liczbę szpiegów spośród wszystkich uczestników. ' +
        'Wszyscy mogą być szpiegami. Role i miejsce pozostają tajne; administrator może je świadomie podejrzeć.',
      'Trafne wskazanie szpiega: +2. Pudło: −1.',
      'Szpieg może w każdej chwili zgadywać miejsce. Trafi: +3 i koniec rundy. Nie ' +
        'trafi: −1 i odpada z rundy.',
    ],
  },
  revolver: {
    intro:
      'Dwie drużyny na zmianę zgadują to samo hasło. Podpowiadacie tylko jednym słowem, ' +
      'bez limitu czasu.',
    points: [
      'W każdej drużynie jedna osoba zgaduje, a pozostali kolejno podpowiadają. Role ' +
        'zmieniają się wraz z kolejnymi hasłami.',
      'Podpowiadasz? Przytrzymaj kartę, aby zobaczyć hasło. Uważaj, kto patrzy.',
      'Nie używaj fragmentów hasła, odmian ani tłumaczeń. Nie powtarzaj podpowiedzi ' +
        'przy tym samym haśle.',
      'Zgadujący ma jedną odpowiedź na kolejkę. Po błędnej kolej przechodzi na przeciwników.',
      'Odgadnięte hasło: +1. Błędy nie odejmują punktów, ale liczba prób jest ograniczona.',
      'Gracie z AI? Podpowiedzi i odpowiedzi wpisujecie na telefonach, a wielkość liter ' +
        'nie ma znaczenia. Prowadzący uruchamia AI i ocenia odpowiedzi.',
    ],
  },
};

// Used by both timed games, with the selected mode once a game is configured.
export const GUESSING_RULES = {
  team: [
    'Tryb „Tylko drużyna”: zgaduje wyłącznie drużyna osoby opisującej. Przeciwnicy ' +
      'słuchają i pilnują zasad.',
    'Opisujący lub administrator wybiera „Zgadnięte +1”. Punkt otrzymuje drużyna ' +
      'opisującego. Pominięcie i naruszenie odejmują jej 1 punkt.',
    'Możesz też przesunąć kartę w prawo, aby zaliczyć hasło (+1), albo w lewo, aby ' +
      'oznaczyć naruszenie (−1). Puść kartę po wyraźnym przesunięciu; krótki gest cofa ' +
      'ją bez zmiany punktów. Przycisk „Pomiń” pozostaje osobną akcją.',
  ],
  all: [
    'Tryb „Wszyscy”: obie drużyny zgadują jednocześnie, także drużyna przeciwna do ' +
      'osoby opisującej. Punkt zdobywa drużyna, która pierwsza poda poprawną odpowiedź.',
    'Opisujący lub administrator wybiera „Zgadli Żółci” albo „Zgadli Czerwoni”, ' +
      'zgodnie z tym, kto odgadł hasło. Dopisek „Twoja drużyna” pomaga rozpoznać własną ' +
      'drużynę.',
    'Pominięcie i naruszenie odejmują 1 punkt drużynie osoby opisującej, niezależnie ' +
      'od tego, kto zgaduje.',
  ],
  choice: [
    'Prowadzący wybiera tryb: „Tylko drużyna” — zgaduje drużyna opisującego; ' +
      '„Wszyscy” — obie drużyny zgadują jednocześnie, a punkt zdobywa ta, która odpowie ' +
      'poprawnie jako pierwsza.',
    'W trybie „Wszyscy” opisujący lub administrator przyznaje punkt przyciskiem ' +
      '„Zgadli Żółci” albo „Zgadli Czerwoni”. Pominięcie i naruszenie zawsze odejmują ' +
      'punkt drużynie opisującego.',
  ],
};

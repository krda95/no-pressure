// Player-facing rules, shown in the lobby and until the first turn starts.
export const RULES = {
  taboo:{intro:'Opisz hasło swojej drużynie, nie używając trzech zakazanych słów. Masz na to ograniczony czas.',points:[
    'Jedna osoba opisuje, pozostali zgadują na głos. Hasło widzi osoba opisująca, a prowadzący może je podejrzeć.',
    'Nie używaj hasła, jego odmian ani zakazanych słów.',
    'Zgadnięte hasło: +1. Pominięcie albo naruszenie zasad: −1.',
    'Zgaduje drużyna osoby opisującej albo wszyscy. Decyduje o tym prowadzący przed grą.'
  ]},
  letter:{intro:'Opisz hasło, używając wyłącznie słów na jedną literę, na przykład P. Masz na to ograniczony czas.',points:[
    'Literę wybiera prowadzący. Dotyczy każdego słowa, także spójników i przyimków.',
    'Zgadujący odpowiadają na głos, bez ograniczeń.',
    'Nie używaj hasła ani jego odmian. Bez gestów i odgłosów.',
    'Zgadnięte hasło: +1. Pominięcie albo naruszenie zasad: −1.'
  ]},
  spy:{intro:'Wszyscy poza szpiegami znają to samo miejsce. Zadawajcie pytania i znajdźcie szpiegów.',points:[
    'Przytrzymaj swoją kartę, aby ją odsłonić. Uważaj, kto patrzy.',
    'Pytajcie się nawzajem na głos. Odpowiadaj tak, żeby nie zdradzić miejsca.',
    'Trafne wskazanie szpiega: +2. Pudło: −1.',
    'Szpieg może w każdej chwili zgadywać miejsce. Trafi: +3 i koniec rundy. Nie trafi: −1 i odpada z rundy.'
  ]},
  revolver:{intro:'Dwie drużyny na zmianę zgadują to samo hasło. Podpowiadacie tylko jednym słowem, bez limitu czasu.',points:[
    'W każdej drużynie jedna osoba zgaduje, a pozostali kolejno podpowiadają. Role zmieniają się wraz z kolejnymi hasłami.',
    'Podpowiadasz? Przytrzymaj kartę, aby zobaczyć hasło. Uważaj, kto patrzy.',
    'Nie używaj fragmentów hasła, odmian ani tłumaczeń. Nie powtarzaj podpowiedzi przy tym samym haśle.',
    'Zgadujący ma jedną odpowiedź na kolejkę. Po błędnej kolej przechodzi na przeciwników.',
    'Odgadnięte hasło: +1. Błędy nie odejmują punktów, ale liczba prób jest ograniczona.'
  ]}
};

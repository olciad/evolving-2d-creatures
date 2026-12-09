# Stwory 2D
Projekt z Programowania Genetycznego

## Opis stworzenia

Stworzenie to zbiór stawów i łączących je mięśni. Jest reprezentowane przez graf w którym węzły to stawy a krawędzie to mięśnie.

### Model mięśnia

Każdy mięsień łączy dwa stawy i posiada:

| Parametr | Znaczenie |
| ---------- | ----------- |
| `extended_length` | Docelowa długość mięśnia w fazie rozciągnięcia |
| `contracted_length` | Docelowa długość mięśnia w fazie skurczu |
| `strength` | Siła mięśnia, czyli jego sztywność |

Mięsień cały czas dąży do osiągnięcia określonej długości.

- Jeśli stawy są za daleko od siebie – mięsień je przyciąga.
- Jeśli stawy są za blisko – mięsień je odpycha.
- Jeśli odległość jest równa docelowej długości – mięsień nie wywiera siły.

Wartość siły:

$ F = strength \cdot (d - rest\_length) $

Każdy mięsień ma własny czas skurczu i rozciągnięcia determinowane przez wewnętrzyny zegar. 

Mięsień posiada tez tłumienie wyrazone wzorem:

$ F = k(d-L) + c v $

#### Specyfikacja budowy

| Parametr | Opis | Ewolucja |
| -------- | ---- | -------- |
| node_a | Indeks pierwszego stawu | Nie |
| node_b | Indeks drugiego stawu | Nie |
| extended_length | Docelowa długość podczas rozciągnięcia | Tak |
| contracted_length | Docelowa długość podczas skurczu | Tak |
| strength | Siła dążenia do długości docelowej | Tak |
| extension_time | Czas trwania rozciągania | Tak |
| contraction_time | Czas trwania skurczu |Tak | 

### Model stawu

#### Specyfikacja budowy

| Parametr | Wartość / charakter |
| -------- | ------------------- |
| position | Położenie stawu w symulacji |
| radius | Stały promień dla wszystkich stawów |
| mass | Stała masa dla wszystkich stawów |
| friction | Współczynnik tarcia, ewoluowany |

### Dodatkowe cechy

### Spręzystość kątowa

Początkowy kąt jest zapamiętany i traktowany go jako kąt równowagi.
- Gdy kąt się zmienia, mechanizm generuje siłę próbującą przywrócić poprzedni kąt.
- Im większe odchylenie, tym większa siła przywracająca.
- Parametr sztywności określa, jak mocno stworzenie opiera się deformacji.
Dzięki temu stworzenie może się zginać, ale nie powinno dowolnie zapadać się do linii.

- Każdy staw połączony z co najmniej dwoma mięśniami będzie miał sprężystość kątową.
- Kąt równowagi zapamiętujemy z początkowego ułożenia stworzenia.
- Każdy osobnik może mieć inny kształt.
- Sprężystość pozwala na odkształcenia, ale przeciwdziała nadmiernemu spłaszczeniu.
- Sztywność kątowa jest na razie stałym parametrem, a nie częścią genotypu.

$ F_{\text{kątowa}} = k \cdot (\theta - \theta_0) $

Gdzie:
- $ k $– sztywność kątowa (stały parametr na początek),
- $ \theta $– aktualny kąt,
- $ \theta_0 $– początkowy, zapamiętany kąt.

## Uruchamianie

Projekt korzysta z `uv`. Wszystkie komendy odpalamy z katalogu repozytorium.

```bash
uv sync
```

Program ma jedną komendę z pięcioma podkomendami:

```bash
uv run evolving-2d-creatures <podkomenda> [flagi]
```

| Podkomenda | Co robi |
| ---------- | ------- |
| `evolve` | Jeden przebieg ewolucji |
| `random` | Baseline: przeszukiwanie losowe |
| `experiment` | Wszystkie przebiegi z karty projektu |
| `benchmark` | Pomiar czasu jednej oceny |
| `view` | Animacja zapisanego stwora |

Opis flag każdej podkomendy: `uv run evolving-2d-creatures <podkomenda> --help`.

### `evolve` – jeden przebieg ewolucji

```bash
uv run evolving-2d-creatures evolve --variant full --seed 0
```

| Flaga | Domyślnie | Opis |
| ----- | --------- | ---- |
| `--variant {full,fixed}` | `full` | `full`: ewoluuje ciało i sterowanie; `fixed`: stałe ciało z 4 węzłów, ewoluuje tylko sterowanie |
| `--seed N` | `0` | Ziarno losowości; to samo ziarno daje ten sam przebieg |
| `--out KATALOG` | `results/<wariant>/seed_<ziarno>` | Katalog na wyniki |
| `--workers N` | liczba rdzeni − 1 | Liczba procesów oceniających równolegle |
| `--population N` | `100` | Rozmiar populacji |
| `--generations N` | `50` | Liczba pokoleń po pokoleniu zerowym |
| `--tournament N` | `3` | Rozmiar turnieju |
| `--elites N` | `2` | Ile najlepszych osobników przechodzi bez zmian |
| `--crossover-rate P` | `0.7` | Prawdopodobieństwo krzyżowania; `0` to sama mutacja (plan B z karty) |
| `--parameter-rate P` | `0.15` | Prawdopodobieństwo mutacji pojedynczego parametru |
| `--structural-rate P` | `0.2` | Prawdopodobieństwo mutacji strukturalnej (tylko wariant `full`) |

Liczba ocen w przebiegu to `population × (generations + 1)`, domyślnie 5100.

### `random` – baseline

```bash
uv run evolving-2d-creatures random --seed 0
```

| Flaga | Domyślnie | Opis |
| ----- | --------- | ---- |
| `--evaluations N` | `5100` | Budżet ocen, czyli liczba losowych stworów |
| `--batch N` | `100` | Ile stworów przypada na jeden wiersz historii |
| `--seed N` | `0` | Ziarno losowości |
| `--out KATALOG` | `results/random/seed_<ziarno>` | Katalog na wyniki |
| `--workers N` | liczba rdzeni − 1 | Liczba procesów oceniających równolegle |

### `experiment` – wszystkie przebiegi z karty

Dla każdego ziarna puszcza pełną ewolucję, stałe ciało i baseline z tym samym budżetem ocen, a na końcu wypisuje najlepszy wynik każdego przebiegu.

```bash
uv run evolving-2d-creatures experiment
```

| Flaga | Domyślnie | Opis |
| ----- | --------- | ---- |
| `--seeds N` | `5` | Liczba ziaren (ziarna `0..N-1`); łącznie `3 × N` przebiegów |
| `--out KATALOG` | `results` | Katalog główny na wyniki |
| `--workers N` | liczba rdzeni − 1 | Liczba procesów oceniających równolegle |

Przyjmuje też flagi algorytmu z `evolve`: `--population`, `--generations`, `--tournament`, `--elites`, `--crossover-rate`, `--parameter-rate`, `--structural-rate`.

### `benchmark` – czas jednej oceny

Ocenia losowe stwory na jednym rdzeniu i podaje średni czas oceny.

```bash
uv run evolving-2d-creatures benchmark
```

| Flaga | Domyślnie | Opis |
| ----- | --------- | ---- |
| `--count N` | `100` | Liczba ocenianych stworów |
| `--seed N` | `0` | Ziarno losowości |

### `view` – animacja stwora

Otwiera okno z symulacją zapisanego stwora w tych samych warunkach, w jakich był oceniany. Kamera jedzie za stworem, u góry widać czas i dystans. Po 15 s symulacja zatrzymuje się na ostatniej klatce.

```bash
uv run evolving-2d-creatures view results/full/seed_3/best.json
```

| Argument | Opis |
| -------- | ---- |
| `genome` | Ścieżka do pliku `best.json` |

### Testy

```bash
uv run --with pytest pytest tests
```

## Wyniki

Każdy przebieg zapisuje w swoim katalogu trzy pliki:

| Plik | Zawartość |
| ---- | --------- |
| `history.csv` | Jeden wiersz na pokolenie (dane do wykresów) |
| `best.json` | Genotyp najlepszego stwora przebiegu (do `view`) |
| `config.json` | Ustawienia, z jakimi przebieg został uruchomiony |

Kolumny `history.csv`:

| Kolumna | Znaczenie |
| ------- | --------- |
| `generation` | Numer pokolenia (w baseline: numer paczki losowych stworów) |
| `evaluations` | Liczba ocen wykonanych do końca tego pokolenia |
| `best_fitness` | Najlepszy fitness w pokoleniu |
| `mean_fitness` | Średni fitness w pokoleniu |
| `median_fitness` | Mediana fitnessu w pokoleniu |
| `best_so_far` | Najlepszy fitness od początku przebiegu |
| `mean_joints` | Średnia liczba stawów (węzłów) w populacji |
| `mean_muscles` | Średnia liczba mięśni w populacji |
| `best_joints` | Liczba stawów najlepszego osobnika pokolenia |
| `best_muscles` | Liczba mięśni najlepszego osobnika pokolenia |
| `seconds` | Czas od startu przebiegu |

Fitness to przesunięcie środka masy stwora w prawo po 15 s symulacji. Ruch w lewo daje wynik ujemny, a symulacja, która się rozsypała, dostaje −1000.

### Wyniki w repozytorium

| Ścieżka | Zawartość |
| ------- | --------- |
| `results/full/seed_3/` | Najlepszy przebieg: ewolucja ciała i sterowania, ziarno 3, populacja 100, 50 pokoleń, fitness najlepszego stwora 12853 |
| `results/benchmark.txt` | Zmierzony czas jednej oceny na 100 losowych stworach: średnio 310 ms |

Przebieg da się odtworzyć komendą `uv run evolving-2d-creatures evolve --variant full --seed 3`.

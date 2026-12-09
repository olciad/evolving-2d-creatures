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
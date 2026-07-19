
## Procjena vrijednosti nekretnine

## Opis projekta
Aplikacija za automatsku procjenu tržišne vrijednosti stambenih nekretnina koristeći mašinsko učenje.

## Funkcionalnosti
- Upload CSV/Excel/ARFF fajlova sa podacima
- Automatsko treniranje i poređenje 6 regresionih modela:
  - Linear Regression, Ridge, Lasso (baseline)
  - Random Forest, Gradient Boosting, XGBoost (napredni)
- Procjena cijene sa intervalom pouzdanosti (80%)
- Cijena po kvadratnom metru
- KNN za pronalaženje sličnih nekretnina
- Vizuelni prikaz uticaja atributa
- What-if simulator za promjenu karakteristika
- Dashboard sa prosječnim cijenama po lokacijama

## Instalacija

```bash
pip install -r requirements.txt 
```

## Funkcionalnosti
- Upload CSV/Excel/ARFF fajlova sa podacima
- Automatsko treniranje i poređenje 6 regresionih modela:
  - Linear Regression, Ridge, Lasso (baseline)
  - Random Forest, Gradient Boosting, XGBoost (napredni)
- Procjena cijene sa intervalom pouzdanosti (80%)
- Cijena po kvadratnom metru
- KNN za pronalaženje sličnih nekretnina
- Vizuelni prikaz uticaja atributa
- What-if simulator za promjenu karakteristika
- Dashboard sa prosječnim cijenama po lokacijama

## Tehnologije

Python 3.11
Streamlit
Scikit-learn (Linear Regression, Random Forest, KNN)
XGBoost
Plotly

## Autor
Ivana Dabović

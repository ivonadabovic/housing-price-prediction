# pipeline.py
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.neighbors import NearestNeighbors
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.impute import SimpleImputer
import xgboost as xgb
import streamlit as st
import warnings
warnings.filterwarnings('ignore')

class HousingPredictor:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_names = []
        self.X_train = None
        self.y_train = None
        self.X_train_scaled = None
        self.ciljna_kolona = 'SalePrice'
        self.model_metrics = {}
        self.najbolji_model_ime = None
        
    def ucitaj_podatke(self, uploaded_file):
        """Učitavanje podataka iz CSV, Excel ili ARFF"""
        
        if uploaded_file.name.endswith('.arff'):
            try:
                import arff
                import io
                
                content = uploaded_file.read().decode('utf-8')
                data = arff.loads(content)
                
                atributi = [attr[0] for attr in data['attributes']]
                podaci = data['data']
                df = pd.DataFrame(podaci, columns=atributi)
                uploaded_file.seek(0)
                return df
            except Exception as e:
                st.error(f"Greška pri učitavanju ARFF: {e}")
                return None
                
        elif uploaded_file.name.endswith('.csv'):
            return pd.read_csv(uploaded_file)
        else:
            return pd.read_excel(uploaded_file)
    
    def pronadji_ciljnu_kolonu(self, df):
        """Automatski pronalazi kolonu sa cijenom"""
        
        moguca_imena = ['SalePrice', 'price', 'Price', 'PRICE', 'sale_price', 'SALEPRICE', 'value', 'Value']
        
        for ime in moguca_imena:
            if ime in df.columns:
                self.ciljna_kolona = ime
                return ime
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if numeric_cols:
            self.ciljna_kolona = numeric_cols[-1]
            return numeric_cols[-1]
        
        return None
    
    def ocisti_podatke(self, df):
        """Čišćenje podataka"""
        
        if self.ciljna_kolona in df.columns:
            df = df.dropna(subset=[self.ciljna_kolona])
            
            if df[self.ciljna_kolona].dtype == 'object':
                df[self.ciljna_kolona] = df[self.ciljna_kolona].str.replace(',', '').str.replace('$', '')
                df[self.ciljna_kolona] = pd.to_numeric(df[self.ciljna_kolona], errors='coerce')
                df = df.dropna(subset=[self.ciljna_kolona])
        
        df = df.dropna(how='all')
        return df
    
    def pripremi_atribute(self, df):
        """Priprema atributa za model"""
        
        if self.ciljna_kolona not in df.columns:
            self.pronadji_ciljnu_kolonu(df)
            
            if self.ciljna_kolona not in df.columns:
                st.error("⚠️ Nije pronađena kolona sa cijenama!")
                return None, None
        
        data = df.copy()
        y = data[self.ciljna_kolona]
        X = data.drop(columns=[self.ciljna_kolona])
        
        categorical_cols = X.select_dtypes(include=['object']).columns.tolist()
        numeric_cols = X.select_dtypes(include=['int64', 'float64']).columns.tolist()
        
        st.write(f"📋 Pronađeno {len(numeric_cols)} numeričkih i {len(categorical_cols)} kategorijskih atributa")
        
        for col in categorical_cols:
            X[col] = X[col].fillna('Unknown')
            le = LabelEncoder()
            X[col] = le.fit_transform(X[col].astype(str))
            self.label_encoders[col] = le
        
        for col in numeric_cols:
            X[col] = X[col].fillna(0)
        
        self.feature_names = X.columns.tolist()
        
        X = X.fillna(0)
        y = y.fillna(0)
        
        return X, y
    
    def treniraj_modele(self, X, y):
        """Treniranje modela - Linearna regresija, Random Forest, XGBoost"""
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        self.X_train = X_train
        self.y_train = y_train
        
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        self.X_train_scaled = X_train_scaled
        
        # Definisi modele
        modeli = {
            'Linear Regression': LinearRegression(),
            'Ridge Regression': Ridge(alpha=1.0),
            'Lasso Regression': Lasso(alpha=0.001),
            'Random Forest': RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1),
            'Gradient Boosting': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'XGBoost': xgb.XGBRegressor(n_estimators=100, random_state=42, n_jobs=-1)
        }
        
        najbolji_r2 = -np.inf
        najbolji_model = None
        najbolji_ime = None
        
        st.subheader("📊 Performanse modela")
        
        for ime, model in modeli.items():
            try:
                if ime in ['Linear Regression', 'Ridge Regression', 'Lasso Regression']:
                    model.fit(X_train_scaled, y_train)
                    pred = model.predict(X_test_scaled)
                else:
                    model.fit(X_train, y_train)
                    pred = model.predict(X_test)
                
                r2 = r2_score(y_test, pred)
                mae = mean_absolute_error(y_test, pred)
                rmse = np.sqrt(mean_squared_error(y_test, pred))
                
                self.model_metrics[ime] = {'r2': r2, 'mae': mae, 'rmse': rmse}
                
                if r2 > najbolji_r2:
                    najbolji_r2 = r2
                    najbolji_model = model
                    najbolji_ime = ime
                    
            except Exception as e:
                st.warning(f"⚠️ {ime} nije uspio: {e}")
        
        self.model = najbolji_model
        self.najbolji_model_ime = najbolji_ime
        
        st.success(f"✅ Najbolji model: **{najbolji_ime}** (R² = {najbolji_r2:.4f})")
        
        if najbolji_ime in self.model_metrics:
            m = self.model_metrics[najbolji_ime]
            col1, col2, col3 = st.columns(3)
            col1.metric("R²", f"{m['r2']:.4f}")
            col2.metric("MAE", f"{m['mae']:,.0f}€")
            col3.metric("RMSE", f"{m['rmse']:,.0f}€")
        
        return najbolji_model, najbolji_ime
    
    def predvidi_cijenu(self, karakteristike):
        """Predikcija cijene - RADI SA KATEGORIJSKIM VARIJABLAMA"""
        
        if len(karakteristike) != len(self.feature_names):
            return 0
        
        # Pretvori sve u brojeve (float)
        karakteristike_float = []
        for i, val in enumerate(karakteristike):
            try:
                karakteristike_float.append(float(val))
            except (ValueError, TypeError):
                karakteristike_float.append(0)
        
        df = pd.DataFrame([karakteristike_float], columns=self.feature_names)
        df = df.fillna(0)
        df_scaled = self.scaler.transform(df)
        
        try:
            cijena = self.model.predict(df_scaled)[0]
        except:
            cijena = self.model.predict(df)[0]
        
        return max(0, cijena)
    
    def interval_cijene(self, cijena, postotak=20):
        """Interval pouzdanosti"""
        donja = cijena * (1 - postotak/100)
        gornja = cijena * (1 + postotak/100)
        return max(0, donja), gornja
    
    def cijena_po_kvadratu(self, cijena, povrsina):
        """Cijena po kvadratnom metru - pretvara stope u metre"""
        if povrsina and povrsina > 0:
            # 1 sq ft = 0.0929 m²
            povrsina_m2 = povrsina * 0.0929
            return cijena / povrsina_m2
        return 0
    
    def slične_nekretnine(self, karakteristike, k=5):
        """KNN - pronalaženje sličnih - SA SVIM ATRIBUTIMA"""
        
        if len(karakteristike) != len(self.feature_names):
            st.error(f"❌ Greška: {len(karakteristike)} atributa, očekuje se {len(self.feature_names)}")
            return [], []
        
        if self.X_train_scaled is None or len(self.X_train_scaled) < k:
            return [], []
        
        # KORISTI SVE ATRIBUTE za KNN
        knn = NearestNeighbors(n_neighbors=min(k, len(self.X_train_scaled)), metric='euclidean')
        knn.fit(self.X_train_scaled)
        
        # Pretvori sve u brojeve
        karakteristike_float = []
        for val in karakteristike:
            try:
                karakteristike_float.append(float(val))
            except (ValueError, TypeError):
                karakteristike_float.append(0)
        
        df = pd.DataFrame([karakteristike_float], columns=self.feature_names)
        df = df.fillna(0)
        df_scaled = self.scaler.transform(df)
        
        distances, indices = knn.kneighbors(df_scaled)
        
        return indices[0], distances[0]
    
    def feature_importance(self):
        """Važnost atributa"""
        
        if self.model is None:
            return None, None
        
        if hasattr(self.model, 'feature_importances_'):
            importance = self.model.feature_importances_
        elif hasattr(self.model, 'coef_'):
            importance = np.abs(self.model.coef_)
        else:
            return None, None
        
        sorted_idx = np.argsort(importance)[::-1]
        imena = [self.feature_names[i] for i in sorted_idx]
        vrijednosti = importance[sorted_idx]
        
        return imena, vrijednosti


def pokreni_pipeline(uploaded_file):
    """Glavna funkcija"""
    
    predictor = HousingPredictor()
    
    df = predictor.ucitaj_podatke(uploaded_file)
    
    if df is None:
        return None, None
    
    st.write(f"📊 Učitano {len(df)} redova i {len(df.columns)} kolona")
    
    ciljna = predictor.pronadji_ciljnu_kolonu(df)
    if ciljna is None:
        st.error("⚠️ Nije pronađena kolona sa cijenama!")
        return None, None
    
    st.write(f"🎯 Ciljna kolona: **{ciljna}**")
    
    df = predictor.ocisti_podatke(df)
    st.write(f"🧹 Nakon čišćenja: {len(df)} redova")
    
    X, y = predictor.pripremi_atribute(df)
    
    if X is None:
        return None, None
    
    st.write(f"📋 {len(X.columns)} atributa")
    
    model, ime = predictor.treniraj_modele(X, y)
    
    if model is None:
        st.error("❌ Nijedan model nije istreniran!")
        return None, None
    
    return predictor, df
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

# --- Konfigurasi Halaman Streamlit ---
st.set_page_config(
    page_title="Kalkulator MA Fleksibel",
    layout="wide",
    initial_sidebar_state="expanded"
)

# @st.cache_data untuk caching data yang diunggah
@st.cache_data
def load_data(uploaded_file, delimiter, header_row_index=0):
    """Fungsi untuk memuat data dengan delimiter dan menangani header non-standar."""
    try:
        uploaded_file.seek(0)
        # Menggunakan header=header_row_index untuk menangani baris header yang tidak di baris 0
        df = pd.read_csv(uploaded_file, sep=delimiter, engine='python', header=header_row_index)
        return df
    except Exception as e:
        # Menambahkan pesan yang lebih jelas tentang header
        st.error(f"Gagal membaca file CSV. Pastikan Delimiter benar dan Baris Header sudah dipilih. Error: {e}")
        return None

## 📊 Fungsi Utama Aplikasi
def main():
    st.title("📈 Kalkulator & Visualisator Moving Average (MA) Fleksibel")
    st.markdown("""
        Unggah file CSV Anda. Pilih kolom **Tanggal** dan **Nilai** secara manual, 
        lalu atur parameter MA di sidebar.
    """)

    # --- 1. Sidebar untuk Input Parameter MA ---
    st.sidebar.header("⚙️ Pengaturan Moving Average")

    ma_type = st.sidebar.radio(
        "Pilih Tipe Moving Average:",
        ("Simple Moving Average (SMA)", "Exponential Moving Average (EMA)")
    )
    
    window = st.sidebar.slider(
        "Pilih Periode (Window) MA:",
        min_value=2,
        max_value=100,
        value=20,
        step=1
    )
    
    # --- 2. Input Data (Upload dan Pengaturan) ---
    st.header("📥 Input Data Deret Waktu")
    
    col1, col2, col3 = st.columns([1, 1, 1])
    
    with col1:
        uploaded_file = st.file_uploader(
            "Unggah file CSV Anda:",
            type=["csv"]
        )

    with col2:
        delimiter = st.selectbox(
            "Pilih Delimiter/Pemisah Kolom:",
            [',', ';', '\t'],
            format_func=lambda x: {',': 'Koma (,)', ';': 'Semi-kolon (;)', '\t': 'Tab (\t)'}.get(x, x),
            index=1 # Default ke Semi-kolon (;)
        )
    
    with col3:
        # Menambahkan opsi untuk menentukan baris header (untuk data yang memiliki banyak header)
        header_row_input = st.number_input("Baris Header (Mulai dari 0):", min_value=0, value=0, step=1)
        header_row_index = int(header_row_input) if header_row_input is not None else 0
    
    df_original = None
    data_source_name = ""

    if uploaded_file is not None:
        # Menggunakan fungsi load_data yang diperbarui
        df_original = load_data(uploaded_file, delimiter, header_row_index)
        data_source_name = f"Data dari file: **{uploaded_file.name}**"

    else:
        # --- Contoh Data Dummy (Placeholder) ---
        st.info("Tidak ada file diunggah. Menggunakan **Contoh Data Dummy**.")
        data_source_name = "**Contoh Data Dummy**"
        # Membuat data dummy
        start_date = pd.to_datetime('2024-01-01')
        dates = pd.to_datetime([start_date + pd.Timedelta(days=i) for i in range(100)])
        np.random.seed(42)
        base_price = 100
        prices = base_price + np.random.normal(0, 1, 100).cumsum()
        df_original = pd.DataFrame({'Date': dates, 'Closing_Price': prices.round(2)})
        
    if df_original is None or df_original.empty:
        return

    # --- 3. Pemilihan Kolom Manual ---
    st.subheader("Pilih Kolom Data yang Relevan")
    all_columns = df_original.columns.tolist()

    if not all_columns:
        st.error("File yang diunggah kosong atau tidak terformat dengan benar.")
        return

    col_date, col_value = st.columns(2)
    
    with col_date:
        # Logika pemilihan default
        default_date_idx = 0
        for i, col in enumerate(all_columns):
            if 'date' in str(col).lower() or 'tanggal' in str(col).lower():
                default_date_idx = i
                break

        date_col = st.selectbox(
            "Kolom Tanggal (Date/Time):",
            all_columns,
            index=default_date_idx
        )

    with col_value:
        # Logika pemilihan default
        default_value_idx = len(all_columns) - 1
        for i, col in enumerate(all_columns):
            if 'price' in str(col).lower() or 'nilai' in str(col).lower() or 'close' in str(col).lower() or 'kurs' in str(col).lower():
                default_value_idx = i
                break

        value_col = st.selectbox(
            "Kolom Nilai (Value/Price):",
            all_columns,
            index=default_value_idx
        )

    # Menambahkan opsi untuk menangani koma desimal
    st.caption("❗ Jika konversi Nilai gagal, centang opsi berikut:")
    use_comma_as_decimal = st.checkbox("Gunakan Koma (,) sebagai pemisah desimal (misal: 12,500 bukan 12.500)", value=False)
    
    # Buat DataFrame kerja dengan nama kolom standar
    try:
        # Logika rename yang menyebabkan error diganti dengan penggunaan nama kolom statis
        df = df_original[[date_col, value_col]].rename(columns={date_col: 'Tanggal', value_col: 'Nilai'}).copy()
    except KeyError:
        # Jika salah pilih kolom
        st.error(f"Kolom '{date_col}' atau '{value_col}' tidak ditemukan di data. Mohon periksa kembali pilihan Anda atau Baris Header.")
        return

    # --- Pembersihan dan Persiapan Data (FINAL FIX) ---
    
    # 1. Konversi Nilai (Termasuk Penanganan Koma Desimal)
    if use_comma_as_decimal:
        # Ubah koma desimal menjadi titik desimal agar Pandas dapat membacanya sebagai float
        df['Nilai'] = df['Nilai'].astype(str).str.replace('.', '', regex=False).str.replace(',', '.', regex=False)

    df['Nilai'] = pd.to_numeric(df['Nilai'], errors='coerce')

    # 2. Konversi Tanggal (Penyederhanaan: Mengandalkan Inferensi Otomatis Pandas)
    df['Tanggal'] = pd.to_datetime(df['Tanggal'], errors='coerce')
    
    # 3. Pembersihan Data Akhir
    df = df.dropna(subset=['Tanggal', 'Nilai']).sort_values('Tanggal')
    
    if df.empty:
        st.error("Data kosong setelah membersihkan nilai yang hilang atau format yang salah. Pastikan pilihan kolom benar, Delimiter, dan coba centang opsi Koma Desimal.")
        return

    st.success(f"Analisis dimulai: Menggunakan kolom **'{date_col}'** sebagai Tanggal dan **'{value_col}'** sebagai Nilai. Total data: {len(df)} baris.")

    # --- 4. Perhitungan Moving Average ---
    
    max_window = len(df) - 1
    if window > max_window:
        window = max_window if max_window >= 2 else 2
        st.warning(f"Periode MA terlalu besar. Menggunakan window maksimum yang diizinkan: {window}")
    
    ma_column_name = f"{ma_type.split(' ')[0]} ({window} Period)"

    if "SMA" in ma_type:
        df[ma_column_name] = df['Nilai'].rolling(window=window).mean()
    
    elif "EMA" in ma_type:
        df[ma_column_name] = df['Nilai'].ewm(span=window, adjust=False).mean()

    # --- 5. Output dan Visualisasi ---
    
    st.header(f"✨ Hasil Perhitungan: {ma_column_name}")

    st.subheader("Grafik Deret Waktu dan Moving Average")
    
    fig = px.line(
        df,
        x='Tanggal',
        y=['Nilai', ma_column_name],
        title=f'{ma_type} {window} Periode dari {data_source_name}',
        labels={
            'Nilai': f'Nilai Asli ({value_col})', 
            ma_column_name: ma_column_name,
            'Tanggal': 'Tanggal',
            'value': 'Nilai'
        },
        template="plotly_white"
    )
    
    fig.update_traces(
        selector=dict(name='Nilai'), 
        line=dict(color='blue', width=1.5),
        name=f"Nilai Asli ({value_col})"
    )
    fig.update_traces(
        selector=dict(name=ma_column_name), 
        line=dict(color='red', width=2),
        name=ma_column_name
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Tabel Data dengan Nilai Moving Average")
    st.dataframe(df[['Tanggal', 'Nilai', ma_column_name]].tail(15)) 
    st.caption(f"Menampilkan 15 baris data terakhir. Perhitungan menggunakan {ma_type}.")

if __name__ == "__main__":
    main()
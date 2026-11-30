# Dataset Angkringan Senja (Data Sintetis)

Dataset ini dibuat untuk proyek akhir Visualisasi Data: dashboard manajemen bisnis angkringan.
Semua data bersifat sintetis/fiktif, bukan data transaksi bisnis nyata.

## Ringkasan
- Periode transaksi: 1–30 Oktober 2026
- Jumlah pesanan: 1.000 baris
- Jumlah detail item: 2192 baris
- Cabang: 3 lokasi fiktif di Padang
- File CSV: 9 tabel
- Seed random: 42

## Daftar file
- `orders.csv`: satu baris per pesanan; PK `order_id`.
- `order_items.csv`: rincian menu per pesanan; FK `order_id`, `menu_id`.
- `menu.csv`: master menu, kategori, harga jual, dan biaya bahan per porsi.
- `menu_cost.csv`: ringkasan harga pokok dan margin per menu.
- `branches.csv`: master cabang dan koordinat untuk peta.
- `inventory.csv`: snapshot stok bahan per cabang.
- `tables.csv`: master meja dan kapasitas.
- `feedback.csv`: rating dan ulasan pelanggan; FK `order_id`.
- `staff.csv`: master pegawai per cabang.

## Relasi utama
- `orders.order_id` 1—N `order_items.order_id`
- `menu.menu_id` 1—N `order_items.menu_id`
- `branches.branch_id` 1—N `orders.branch_id`
- `branches.branch_id` 1—N `inventory.branch_id`
- `branches.branch_id` 1—N `tables.branch_id`
- `branches.branch_id` 1—N `staff.branch_id`
- `orders.order_id` 1—0/1 `feedback.order_id`

## Catatan analisis
- Pesanan batal tetap memiliki detail item sintetis; keluarkan `order_status != 'Selesai'` saat menghitung revenue aktual.
- Revenue bersih dapat dihitung dari `total_amount` untuk pesanan selesai.
- Food cost aktual dapat dihitung dari `order_items.line_food_cost` untuk pesanan selesai.
- Profit kotor = revenue - food cost.
- Pesanan terlambat dapat didefinisikan sebagai `preparation_time_min > 20`.
- Gunakan `order_datetime` untuk analisis jam ramai.
- Koordinat cabang bersifat perkiraan untuk latihan peta, bukan alamat navigasi.

# Otel Rezervasyon Yönetim Sistemi

## Kurulum

Python 3.12 ortamında gerekli bağımlılıkları yükleyin:

```bash
pip install -r requirements.txt
```

## Çalıştırma

Uygulamayı proje kök dizininden başlatın:

```bash
python main.py
```

İlk çalıştırmada `otel.db` SQLite veritabanı ve sentetik örnek veriler otomatik olarak oluşturulur. Giriş ekranından **Kayıt Ol / Hesap Oluştur** düğmesiyle yeni hesap da oluşturabilirsiniz.

## Test

Servis katmanı ve iş kuralı testlerini çalıştırmak için:

```bash
pytest
```

## Örnek Kullanıcı Giriş Bilgileri

| Rol / Departman | E-posta | Telefon | Şifre |
| --- | --- | --- | --- |
| Otel Yöneticisi | `yonetici@otel.com` | `05321000001` | `yonetici123` |
| Resepsiyon Görevlisi | `resepsiyon@otel.com` | `05321000002` | `resepsiyon123` |
| Muhasebe | `muhasebe@otel.com` | `05321000003` | `muhasebe123` |
| Teknik Departman | `teknik@otel.com` | `05321000004` | `teknik123` |
| Bellboy | `bellboy@otel.com` | `05321000005` | `bellboy123` |
| Şef | `sef@otel.com` | `05321000006` | `sef123` |
| Komi | `komi@otel.com` | `05321000007` | `komi123` |
| Garson | `garson@otel.com` | `05321000008` | `garson123` |
| Aşçı | `asci@otel.com` | `05321000009` | `asci123` |
| House Keeper (HK) | `hk@otel.com` | `05321000010` | `hk1234` |

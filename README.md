# 🤖 Telegram Moderasyon & Karşılama Botu

Telegram gruplarını yönetmek için Türkçe, kendi sunucunuzda çalıştırabileceğiniz bir bot. Python ve [python-telegram-bot](https://python-telegram-bot.org/) ile yazıldı, veriler SQLite'ta tutulur.

## Özellikler
- 👋 Yeni üyeleri özelleştirilebilir mesajla karşılama (`{isim}`, `{grup}`)
- 📜 Grup kuralları (`/kurallar`)
- ⚠️ Uyarı sistemi: limit dolunca (varsayılan 3) kişiyi gruptan atar
- 🔇 Süreli veya süresiz susturma, 🚪 atma, 🔨 yasaklama
- 🔗 Yönetici olmayanların link paylaşmasını engelleme (mesajı siler + uyarır)
- Her grubun ayarları ve uyarıları ayrı tutulur

## Komutlar
| Komut | Kim | Açıklama |
|---|---|---|
| `/yardim` | Herkes | Komut listesi |
| `/kurallar` | Herkes | Kuralları göster |
| `/uyarilar` | Herkes | Uyarı sayısı (yanıtlarsan o kişininki) |
| `/id` | Herkes | Kullanıcı ve sohbet ID'si |
| `/uyar [sebep]` | Yönetici (yanıtla) | Uyarı ver |
| `/uyarisil` | Yönetici (yanıtla) | Uyarıları sıfırla |
| `/sustur [dakika]` | Yönetici (yanıtla) | Sustur |
| `/susturkaldir` | Yönetici (yanıtla) | Susturmayı kaldır |
| `/at` | Yönetici (yanıtla) | Gruptan at (geri katılabilir) |
| `/ban` | Yönetici (yanıtla) | Kalıcı yasakla |
| `/kurallarayarla metin` | Yönetici | Kuralları belirle |
| `/hosgeldin metin` | Yönetici | Karşılama mesajını belirle |
| `/linkengel acik\|kapali` | Yönetici | Link engelleme |

Bot yöneticilere işlem yapmaz.

## Kurulum
1. Telegram'da [@BotFather](https://t.me/BotFather)'a `/newbot` yazıp token alın.
2. BotFather'da `/setprivacy` → botunuzu seçin → **Disable** (grup mesajlarını görebilmesi için gerekli). 
3. Projeyi kurun:
   ```bash
   git clone https://github.com/buurakosee/telegram-mod-bot.git
   cd telegram-mod-bot
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env   # BOT_TOKEN değerini yazın
   python bot.py
   ```
4. Botu grubunuza ekleyip **yönetici** yapın. Şu yetkiler gerekir: mesaj silme, üye kısıtlama/yasaklama.

### Docker
```bash
docker build -t modbot .
docker run -d --restart=always -e BOT_TOKEN=xxx -v modbot-data:/data modbot
```

## Güvenlik
- Token'ı **asla** repoya yüklemeyin. `.env` dosyası `.gitignore` içindedir.
- Token sızdıysa BotFather'da `/revoke` ile yenileyin.

## Testler
```bash
python -m unittest -v
```

## Geliştirici
Burak Köse · Plate Medya Prodüksiyon · [@buurakosee](https://github.com/buurakosee)

## Lisans
MIT

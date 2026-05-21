# WSN Tabanlı Veri Merkezi Simülasyonu

Bu proje, Kablosuz Algılayıcı Ağlar dersi için geliştirilmiş 2.5D görünümlü canlı WSN ağ simülasyonudur.

## Proje Konusu

WSN Tabanlı Veri Merkezi Ortamında Isı Dağılımı, Kablosuz Veri İletimi ve Akıllı Soğutma Optimizasyonu Simülasyonu

## Amaç

Bu simülasyonda veri merkezi ortamında bulunan sensör düğümleri sıcaklık verisini algılar. Sıcaklık belirlenen eşik değeri aştığında sensör düğümü paket üretir ve bu paket multi-hop kablosuz iletişim ile base station’a gönderilir.

## Özellikler

- 2.5D canlı WSN ağ simülasyonu
- Sensör node’ları
- Base station
- RSSI tabanlı kablosuz bağlantılar
- Multi-hop routing
- Paket animasyonu
- Paket kaybı simülasyonu
- Enerji tüketimi
- PDR hesaplama
- Event-driven veri iletimi
- Veri merkezi server rack modeli
- Sıcaklık eşiğine göre paket üretimi

## Kullanılan Teknolojiler

- Python
- Tkinter
- NumPy
- Math
- Random
- Heapq

## Kurulum

Önce gerekli kütüphaneyi yükleyin:

```bash
pip install -r requirements.txt
"""Refait les images Rockstar du site (assets/rs_*.jpg et hero) en 1920x1080 depuis les originaux 4K.
Source : https://www.rockstargames.com/VI/downloads (GTAVI_Screenshots.zip). Usage : python3 outils/images_4k.py <dossier des .jpg 4K>"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "")
M = {
    "hero-vice-city.jpg": "Vice_City_01.jpg",
    "rs_grassrivers_05.jpg": "Grassrivers_05.jpg",
    "rs_grassrivers_alligators.jpg": "Grassrivers_03.jpg",
    "rs_grassrivers_hydroglisseur.jpg": "Grassrivers_03.jpg",
    "rs_grassrivers_pilotis.jpg": "Grassrivers_02.jpg",
    "rs_grassrivers_poursuite.jpg": "Grassrivers_04.jpg",
    "rs_jason_lucia.jpg": "Jason_and_Lucia_01.jpg",
    "rs_jason_lucia_03.jpg": "Jason_and_Lucia_03.jpg",
    "rs_jason_lucia_04.jpg": "Jason_and_Lucia_04.jpg",
    "rs_jason_lucia_braquage.jpg": "Jason_and_Lucia_02.jpg",
    "rs_jason_lucia_coffre.jpg": "Jason_and_Lucia_02.jpg",
    "rs_jason_lucia_voiture.jpg": "Jason_and_Lucia_03.jpg",
    "rs_kalaga_canyon_motos.jpg": "Mount_Kalaga_National_Park_04.jpg",
    "rs_kalaga_helico_news.jpg": "Mount_Kalaga_National_Park_02.jpg",
    "rs_kalaga_kayak.jpg": "Mount_Kalaga_National_Park_06.jpg",
    "rs_keys_aerien.jpg": "Leonida_Keys_01.jpg",
    "rs_keys_bar.jpg": "Leonida_Keys_03.jpg",
    "rs_keys_bateaux_fete.jpg": "Leonida_Keys_05.jpg",
    "rs_keys_plongee.jpg": "Leonida_Keys_04.jpg",
    "rs_leonida_iguane.jpg": "Leonida_Keys_06.jpg",
    "rs_leonida_keys.jpg": "Leonida_Keys_01.jpg",
    "rs_leonida_keys_01.jpg": "Leonida_Keys_01.jpg",
    "rs_leonida_keys_03.jpg": "Leonida_Keys_03.jpg",
    "rs_leonida_keys_04.jpg": "Leonida_Keys_04.jpg",
    "rs_leonida_keys_07.jpg": "Leonida_Keys_07.jpg",
    "rs_police_pont.jpg": "Vice_City_17.jpg",
    "rs_port_gellhorn_01.jpg": "Port_Gellhorn_01.jpg",
    "rs_port_gellhorn_04.jpg": "Port_Gellhorn_04.jpg",
    "rs_portgellhorn_banlieue.jpg": "Port_Gellhorn_06.jpg",
    "rs_portgellhorn_motel.jpg": "Port_Gellhorn_01.jpg",
    "rs_vice_city_03.jpg": "Vice_City_03.jpg",
    "rs_vice_city_06.jpg": "Vice_City_06.jpg",
    "rs_vice_city_08.jpg": "Vice_City_08.jpg",
    "rs_vice_city_09.jpg": "Vice_City_09.jpg",
    "rs_vice_city_15.jpg": "Vice_City_15.jpg",
    "rs_vice_city_22.jpg": "Vice_City_22.jpg",
    "rs_vice_city_24.jpg": "Vice_City_24.jpg",
    "rs_vice_city_26.jpg": "Vice_City_26.jpg",
    "rs_vice_city_27.jpg": "Vice_City_27.jpg",
    "rs_vicecity_basket.jpg": "Vice_City_03.jpg",
    "rs_vicecity_car.jpg": "Vice_City_24.jpg",
    "rs_vicecity_centre_nuit.jpg": "Vice_City_08.jpg",
    "rs_vicecity_gas_nuit.jpg": "Vice_City_22.jpg",
    "rs_vicecity_marina.jpg": "Vice_City_15.jpg",
    "rs_vicecity_meeting_voitures.jpg": "Vice_City_24.jpg",
    "rs_vicecity_neon_nuit.jpg": "Vice_City_06.jpg",
    "rs_vicecity_night.jpg": "Vice_City_27.jpg",
    "rs_vicecity_piscine_hotel.jpg": "Vice_City_26.jpg",
    "rs_vicecity_plage.jpg": "Vice_City_05.jpg",
    "rs_vicecity_quartier.jpg": "Vice_City_03.jpg",
    "rs_vicecity_rue_fresques.jpg": "Vice_City_09.jpg",
    "rs_vicecity_sign.jpg": "Vice_City_01.jpg",
    "rs_vicecity_skyline_nuit.jpg": "Vice_City_27.jpg",
    "rs_vicecity_tour_helico.jpg": "Vice_City_11.jpg",
    "rs_vicecity_towers.jpg": "Vice_City_10.jpg"
}


def fait(x):
    n, src = x
    m = Image.open(os.path.join(sys.argv[1], src)).convert("RGB")
    m.resize((1920, 1080), 3).save(A + n, quality=76, optimize=True, progressive=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as p:
        list(p.map(fait, M.items()))

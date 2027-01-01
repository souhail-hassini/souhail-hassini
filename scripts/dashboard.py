#!/usr/bin/env python3
"""README de profil en tuiles, inspiré des maquettes choisies. Génère 4 SVG animés :

    docs/hero.svg         nom, disponibilité
    docs/ligne1.svg       contributions · moteur distribué · base rugby
    docs/ligne2.svg       Vigie · stack · ce que je recherche
    docs/feuille_de_route.svg

4 thèmes : emeraude, nuit, mono, verre   (option --theme, ou variable THEME ci-dessous)

Données réelles à chaque exécution (GitHub Actions) : contributions (API GraphQL GitHub,
repli sur la page publique) et météo (Open-Meteo, sans clé).

    python3 scripts/dashboard.py --outdir docs
    python3 scripts/dashboard.py --outdir docs --demo --theme nuit   # exemple, sans réseau
"""
import argparse, json, math, os, random, re, urllib.request
from datetime import date, datetime, timedelta

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:
    PARIS = None

USER = "souhail-hassini"
THEME = "github"

# ---- À METTRE À JOUR au fil du projet Vigie : "fait", "en cours" ou "à faire"
VIGIE = [
    ("Moteur de vérification HTTP", "en cours"),
    ("API et tableau de bord", "à faire"),
    ("Pipeline CI/CD sécurisé", "à faire"),
    ("Déploiement Docker sur Azure", "à faire"),
]

# ---- dépôts lus à chaque exécution (commits, dernière mise à jour, avancement de Vigie)
REPOS = {"rugby": "database-coupe-du-monde-rugby-feminin", "moteur": "mandelbrot-calcul-parallele", "vigie": "vigie"}

THEMES = {
    "github":   dict(tile="#0d1117", edge="#30363d", acc="#3fb950", acc2="#3fb950", acc3="#3fb950", glow="#0d1117", glow2="#0d1117",
                     fg="#e6edf3", dim="#9198a1", mut="#6e7681", chipbg="#388bfd1f", contrib="ribbon", plain=True, rx=6,
                     scale=["#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364"]),
    "aurora":   dict(tile="#0a0e15", edge="#1c2430", acc="#34d399", acc2="#a7f3d0", acc3="#22d3ee", glow="#10b981", glow2="#0891b2",
                     fg="#eef2f6", dim="#8b98a8", mut="#5f6b7a", chipbg="#ffffff07", contrib="ribbon", grad=True),
    "emeraude": dict(tile="#0f151c", edge="#232c37", acc="#3fb950", acc2="#7ee787", glow="#2ea043", glow2="#1b7c83",
                     fg="#e6edf3", dim="#8b949e", mut="#6e7681", chipbg="#ffffff08", contrib="bars3d"),
    "nuit":     dict(tile="#0b1420", edge="#1d2b3d", acc="#38bdf8", acc2="#7dd3fc", glow="#0ea5e9", glow2="#1e3a8a",
                     fg="#e6edf3", dim="#8aa0b6", mut="#5f7389", chipbg="#ffffff08", contrib="line"),
    "mono":     dict(tile="#111214", edge="#2a2c30", acc="#f0883e", acc2="#ffb77c", glow="#f0883e", glow2="#111214",
                     fg="#f0f0f0", dim="#9a9a9a", mut="#6b6b6b", chipbg="#ffffff06", contrib="grid"),
    "verre":    dict(tile="#161b2a", edge="#2e3650", acc="#3fb950", acc2="#7ee787", glow="#8b5cf6", glow2="#14b8a6",
                     fg="#eef1f7", dim="#9aa3b8", mut="#6f7890", chipbg="#ffffff0d", contrib="grid", tileglow=.24),
}

W = 1000
LABELS = {"CONTRIBUTIONS": "Contributions", "MOTEUR DISTRIBUÉ · C": "Moteur de calcul distribué", "BASE RUGBY · SQL": "Base de données rugby",
          "EN CONSTRUCTION · VIGIE": "Vigie, en construction", "STACK": "Stack", "LE HAVRE, FRANCE": "Le Havre",
          "FEUILLE DE ROUTE 2027": "Objectifs 2027"}
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
LOGOS = {  # chemins SVG des logos (Simple Icons, CC0) et couleurs de marque
    'PostgreSQL': ('M23.5594 14.7228a.5269.5269 0 0 0-.0563-.1191c-.139-.2632-.4768-.3418-1.0074-.2321-1.6533.3411-2.2935.1312-2.5256-.0191 1.342-2.0482 2.445-4.522 3.0411-6.8297.2714-1.0507.7982-3.5237.1222-4.7316a1.5641 1.5641 0 0 0-.1509-.235C21.6931.9086 19.8007.0248 17.5099.0005c-1.4947-.0158-2.7705.3461-3.1161.4794a9.449 9.449 0 0 0-.5159-.0816 8.044 8.044 0 0 0-1.3114-.1278c-1.1822-.0184-2.2038.2642-3.0498.8406-.8573-.3211-4.7888-1.645-7.2219.0788C.9359 2.1526.3086 3.8733.4302 6.3043c.0409.818.5069 3.334 1.2423 5.7436.4598 1.5065.9387 2.7019 1.4334 3.582.553.9942 1.1259 1.5933 1.7143 1.7895.4474.1491 1.1327.1441 1.8581-.7279.8012-.9635 1.5903-1.8258 1.9446-2.2069.4351.2355.9064.3625 1.39.3772a.0569.0569 0 0 0 .0004.0041 11.0312 11.0312 0 0 0-.2472.3054c-.3389.4302-.4094.5197-1.5002.7443-.3102.064-1.1344.2339-1.1464.8115-.0025.1224.0329.2309.0919.3268.2269.4231.9216.6097 1.015.6331 1.3345.3335 2.5044.092 3.3714-.6787-.017 2.231.0775 4.4174.3454 5.0874.2212.5529.7618 1.9045 2.4692 1.9043.2505 0 .5263-.0291.8296-.0941 1.7819-.3821 2.5557-1.1696 2.855-2.9059.1503-.8707.4016-2.8753.5388-4.1012.0169-.0703.0357-.1207.057-.1362.0007-.0005.0697-.0471.4272.0307a.3673.3673 0 0 0 .0443.0068l.2539.0223.0149.001c.8468.0384 1.9114-.1426 2.5312-.4308.6438-.2988 1.8057-1.0323 1.5951-1.6698zM2.371 11.8765c-.7435-2.4358-1.1779-4.8851-1.2123-5.5719-.1086-2.1714.4171-3.6829 1.5623-4.4927 1.8367-1.2986 4.8398-.5408 6.108-.13-.0032.0032-.0066.0061-.0098.0094-2.0238 2.044-1.9758 5.536-1.9708 5.7495-.0002.0823.0066.1989.0162.3593.0348.5873.0996 1.6804-.0735 2.9184-.1609 1.1504.1937 2.2764.9728 3.0892.0806.0841.1648.1631.2518.2374-.3468.3714-1.1004 1.1926-1.9025 2.1576-.5677.6825-.9597.5517-1.0886.5087-.3919-.1307-.813-.5871-1.2381-1.3223-.4796-.839-.9635-2.0317-1.4155-3.5126zm6.0072 5.0871c-.1711-.0428-.3271-.1132-.4322-.1772.0889-.0394.2374-.0902.4833-.1409 1.2833-.2641 1.4815-.4506 1.9143-1.0002.0992-.126.2116-.2687.3673-.4426a.3549.3549 0 0 0 .0737-.1298c.1708-.1513.2724-.1099.4369-.0417.156.0646.3078.26.3695.4752.0291.1016.0619.2945-.0452.4444-.9043 1.2658-2.2216 1.2494-3.1676 1.0128zm2.094-3.988-.0525.141c-.133.3566-.2567.6881-.3334 1.003-.6674-.0021-1.3168-.2872-1.8105-.8024-.6279-.6551-.9131-1.5664-.7825-2.5004.1828-1.3079.1153-2.4468.079-3.0586-.005-.0857-.0095-.1607-.0122-.2199.2957-.2621 1.6659-.9962 2.6429-.7724.4459.1022.7176.4057.8305.928.5846 2.7038.0774 3.8307-.3302 4.7363-.084.1866-.1633.3629-.2311.5454zm7.3637 4.5725c-.0169.1768-.0358.376-.0618.5959l-.146.4383a.3547.3547 0 0 0-.0182.1077c-.0059.4747-.054.6489-.115.8693-.0634.2292-.1353.4891-.1794 1.0575-.11 1.4143-.8782 2.2267-2.4172 2.5565-1.5155.3251-1.7843-.4968-2.0212-1.2217a6.5824 6.5824 0 0 0-.0769-.2266c-.2154-.5858-.1911-1.4119-.1574-2.5551.0165-.5612-.0249-1.9013-.3302-2.6462.0044-.2932.0106-.5909.019-.8918a.3529.3529 0 0 0-.0153-.1126 1.4927 1.4927 0 0 0-.0439-.208c-.1226-.4283-.4213-.7866-.7797-.9351-.1424-.059-.4038-.1672-.7178-.0869.067-.276.1831-.5875.309-.9249l.0529-.142c.0595-.16.134-.3257.213-.5012.4265-.9476 1.0106-2.2453.3766-5.1772-.2374-1.0981-1.0304-1.6343-2.2324-1.5098-.7207.0746-1.3799.3654-1.7088.5321a5.6716 5.6716 0 0 0-.1958.1041c.0918-1.1064.4386-3.1741 1.7357-4.4823a4.0306 4.0306 0 0 1 .3033-.276.3532.3532 0 0 0 .1447-.0644c.7524-.5706 1.6945-.8506 2.802-.8325.4091.0067.8017.0339 1.1742.081 1.939.3544 3.2439 1.4468 4.0359 2.3827.8143.9623 1.2552 1.9315 1.4312 2.4543-1.3232-.1346-2.2234.1268-2.6797.779-.9926 1.4189.543 4.1729 1.2811 5.4964.1353.2426.2522.4522.2889.5413.2403.5825.5515.9713.7787 1.2552.0696.087.1372.1714.1885.245-.4008.1155-1.1208.3825-1.0552 1.717-.0123.1563-.0423.4469-.0834.8148-.0461.2077-.0702.4603-.0994.7662zm.8905-1.6211c-.0405-.8316.2691-.9185.5967-1.0105a2.8566 2.8566 0 0 0 .135-.0406 1.202 1.202 0 0 0 .1342.103c.5703.3765 1.5823.4213 3.0068.1344-.2016.1769-.5189.3994-.9533.6011-.4098.1903-1.0957.333-1.7473.3636-.7197.0336-1.0859-.0807-1.1721-.151zm.5695-9.2712c-.0059.3508-.0542.6692-.1054 1.0017-.055.3576-.112.7274-.1264 1.1762-.0142.4368.0404.8909.0932 1.3301.1066.887.216 1.8003-.2075 2.7014a3.5272 3.5272 0 0 1-.1876-.3856c-.0527-.1276-.1669-.3326-.3251-.6162-.6156-1.1041-2.0574-3.6896-1.3193-4.7446.3795-.5427 1.3408-.5661 2.1781-.463zm.2284 7.0137a12.3762 12.3762 0 0 0-.0853-.1074l-.0355-.0444c.7262-1.1995.5842-2.3862.4578-3.4385-.0519-.4318-.1009-.8396-.0885-1.2226.0129-.4061.0666-.7543.1185-1.0911.0639-.415.1288-.8443.1109-1.3505.0134-.0531.0188-.1158.0118-.1902-.0457-.4855-.5999-1.938-1.7294-3.253-.6076-.7073-1.4896-1.4972-2.6889-2.0395.5251-.1066 1.2328-.2035 2.0244-.1859 2.0515.0456 3.6746.8135 4.8242 2.2824a.908.908 0 0 1 .0667.1002c.7231 1.3556-.2762 6.2751-2.9867 10.5405zm-8.8166-6.1162c-.025.1794-.3089.4225-.6211.4225a.5821.5821 0 0 1-.0809-.0056c-.1873-.026-.3765-.144-.5059-.3156-.0458-.0605-.1203-.178-.1055-.2844.0055-.0401.0261-.0985.0925-.1488.1182-.0894.3518-.1226.6096-.0867.3163.0441.6426.1938.6113.4186zm7.9305-.4114c.0111.0792-.049.201-.1531.3102-.0683.0717-.212.1961-.4079.2232a.5456.5456 0 0 1-.075.0052c-.2935 0-.5414-.2344-.5607-.3717-.024-.1765.2641-.3106.5611-.352.297-.0414.6111.0088.6356.1851z', '#4169E1'),
    'C': ('M16.5921 9.1962s-.354-3.298-3.627-3.39c-3.2741-.09-4.9552 2.474-4.9552 6.14 0 3.6651 1.858 6.5972 5.0451 6.5972 3.184 0 3.5381-3.665 3.5381-3.665l6.1041.365s.36 3.31-2.196 5.836c-2.552 2.5241-5.6901 2.9371-7.8762 2.9201-2.19-.017-5.2261.034-8.1602-2.97-2.938-3.0101-3.436-5.9302-3.436-8.8002 0-2.8701.556-6.6702 4.047-9.5502C7.444.72 9.849 0 12.254 0c10.0422 0 10.7172 9.2602 10.7172 9.2602z', '#A8B9CC'),
    'Java': ('M11.915 0 11.7.215C9.515 2.4 7.47 6.39 6.046 10.483c-1.064 1.024-3.633 2.81-3.711 3.551-.093.87 1.746 2.611 1.55 3.235-.198.625-1.304 1.408-1.014 1.939.1.188.823.011 1.277-.491a13.389 13.389 0 0 0-.017 2.14c.076.906.27 1.668.643 2.232.372.563.956.911 1.667.911.397 0 .727-.114 1.024-.264.298-.149.571-.33.91-.5.68-.34 1.634-.666 3.53-.604 1.903.062 2.872.39 3.559.704.687.314 1.15.664 1.925.664.767 0 1.395-.336 1.807-.9.412-.563.631-1.33.72-2.24.06-.623.055-1.32 0-2.066.454.45 1.117.604 1.213.424.29-.53-.816-1.314-1.013-1.937-.198-.624 1.642-2.366 1.549-3.236-.08-.748-2.707-2.568-3.748-3.586C16.428 6.374 14.308 2.394 12.13.215zm.175 6.038a2.95 2.95 0 0 1 2.943 2.942 2.95 2.95 0 0 1-2.943 2.943A2.95 2.95 0 0 1 9.148 8.98a2.95 2.95 0 0 1 2.942-2.942zM8.685 7.983a3.515 3.515 0 0 0-.145.997c0 1.951 1.6 3.55 3.55 3.55 1.95 0 3.55-1.598 3.55-3.55 0-.329-.046-.648-.132-.951.334.095.64.208.915.336a42.699 42.699 0 0 1 2.042 5.829c.678 2.545 1.01 4.92.846 6.607-.082.844-.29 1.51-.606 1.94-.315.431-.713.651-1.315.651-.593 0-.932-.27-1.673-.61-.741-.338-1.825-.694-3.792-.758-1.974-.064-3.073.293-3.821.669-.375.188-.659.373-.911.5s-.466.2-.752.2c-.53 0-.876-.209-1.16-.64-.285-.43-.474-1.101-.545-1.948-.141-1.693.176-4.069.823-6.614a43.155 43.155 0 0 1 1.934-5.783c.348-.167.749-.31 1.192-.425zm-3.382 4.362a.216.216 0 0 1 .13.031c-.166.56-.323 1.116-.463 1.665a33.849 33.849 0 0 0-.547 2.555 3.9 3.9 0 0 0-.2-.39c-.58-1.012-.914-1.642-1.16-2.08.315-.24 1.679-1.755 2.24-1.781zm13.394.01c.562.027 1.926 1.543 2.24 1.783-.246.438-.58 1.068-1.16 2.08a4.428 4.428 0 0 0-.163.309 32.354 32.354 0 0 0-.562-2.49 40.579 40.579 0 0 0-.482-1.652.216.216 0 0 1 .127-.03z', '#ED8B00'),
    'Python': ('M11.858 0c-.978.005-1.913.088-2.736.234C6.7.662 6.26 1.558 6.26 3.21v2.182h5.725v.727H4.111c-1.664 0-3.121 1-3.577 2.903-.526 2.181-.549 3.542 0 5.82.407 1.694 1.379 2.902 3.043 2.902h1.969v-2.616c0-1.89 1.635-3.557 3.576-3.557h5.72c1.591 0 2.862-1.31 2.862-2.91v-5.45c0-1.553-1.309-2.718-2.863-2.977A18 18 0 0 0 11.858 0M8.762 1.755c.591 0 1.074.491 1.074 1.095 0 .601-.483 1.087-1.074 1.087A1.08 1.08 0 0 1 7.688 2.85c0-.604.48-1.095 1.074-1.095m9.656 4.364v2.543c0 1.971-1.671 3.63-3.577 3.63H9.122c-1.566 0-2.862 1.34-2.862 2.91v5.452c0 1.551 1.349 2.464 2.862 2.91 1.813.532 3.55.628 5.72 0 1.44-.418 2.862-1.258 2.862-2.91V18.47h-5.719v-.727h8.582c1.664 0 2.284-1.16 2.862-2.903.598-1.793.573-3.518 0-5.819-.41-1.656-1.196-2.903-2.862-2.903zm-3.216 13.807a1.08 1.08 0 0 1 1.074 1.088c0 .604-.48 1.094-1.074 1.094-.592 0-1.075-.49-1.075-1.094 0-.601.483-1.088 1.075-1.088', '#3776AB'),
    'Linux': ('M12.504 0c-.155 0-.315.008-.48.021-4.226.333-3.105 4.807-3.17 6.298-.076 1.092-.3 1.953-1.05 3.02-.885 1.051-2.127 2.75-2.716 4.521-.278.832-.41 1.684-.287 2.489a.424.424 0 00-.11.135c-.26.268-.45.6-.663.839-.199.199-.485.267-.797.4-.313.136-.658.269-.864.68-.09.189-.136.394-.132.602 0 .199.027.4.055.536.058.399.116.728.04.97-.249.68-.28 1.145-.106 1.484.174.334.535.47.94.601.81.2 1.91.135 2.774.6.926.466 1.866.67 2.616.47.526-.116.97-.464 1.208-.946.587-.003 1.23-.269 2.26-.334.699-.058 1.574.267 2.577.2.025.134.063.198.114.333l.003.003c.391.778 1.113 1.132 1.884 1.071.771-.06 1.592-.536 2.257-1.306.631-.765 1.683-1.084 2.378-1.503.348-.199.629-.469.649-.853.023-.4-.2-.811-.714-1.376v-.097l-.003-.003c-.17-.2-.25-.535-.338-.926-.085-.401-.182-.786-.492-1.046h-.003c-.059-.054-.123-.067-.188-.135a.357.357 0 00-.19-.064c.431-1.278.264-2.55-.173-3.694-.533-1.41-1.465-2.638-2.175-3.483-.796-1.005-1.576-1.957-1.56-3.368.026-2.152.236-6.133-3.544-6.139zm.529 3.405h.013c.213 0 .396.062.584.198.19.135.33.332.438.533.105.259.158.459.166.724 0-.02.006-.04.006-.06v.105a.086.086 0 01-.004-.021l-.004-.024a1.807 1.807 0 01-.15.706.953.953 0 01-.213.335.71.71 0 00-.088-.042c-.104-.045-.198-.064-.284-.133a1.312 1.312 0 00-.22-.066c.05-.06.146-.133.183-.198.053-.128.082-.264.088-.402v-.02a1.21 1.21 0 00-.061-.4c-.045-.134-.101-.2-.183-.333-.084-.066-.167-.132-.267-.132h-.016c-.093 0-.176.03-.262.132a.8.8 0 00-.205.334 1.18 1.18 0 00-.09.4v.019c.002.089.008.179.02.267-.193-.067-.438-.135-.607-.202a1.635 1.635 0 01-.018-.2v-.02a1.772 1.772 0 01.15-.768c.082-.22.232-.406.43-.533a.985.985 0 01.594-.2zm-2.962.059h.036c.142 0 .27.048.399.135.146.129.264.288.344.465.09.199.14.4.153.667v.004c.007.134.006.2-.002.266v.08c-.03.007-.056.018-.083.024-.152.055-.274.135-.393.2.012-.09.013-.18.003-.267v-.015c-.012-.133-.04-.2-.082-.333a.613.613 0 00-.166-.267.248.248 0 00-.183-.064h-.021c-.071.006-.13.04-.186.132a.552.552 0 00-.12.27.944.944 0 00-.023.33v.015c.012.135.037.2.08.334.046.134.098.2.166.268.01.009.02.018.034.024-.07.057-.117.07-.176.136a.304.304 0 01-.131.068 2.62 2.62 0 01-.275-.402 1.772 1.772 0 01-.155-.667 1.759 1.759 0 01.08-.668 1.43 1.43 0 01.283-.535c.128-.133.26-.2.418-.2zm1.37 1.706c.332 0 .733.065 1.216.399.293.2.523.269 1.052.468h.003c.255.136.405.266.478.399v-.131a.571.571 0 01.016.47c-.123.31-.516.643-1.063.842v.002c-.268.135-.501.333-.775.465-.276.135-.588.292-1.012.267a1.139 1.139 0 01-.448-.067 3.566 3.566 0 01-.322-.198c-.195-.135-.363-.332-.612-.465v-.005h-.005c-.4-.246-.616-.512-.686-.71-.07-.268-.005-.47.193-.6.224-.135.38-.271.483-.336.104-.074.143-.102.176-.131h.002v-.003c.169-.202.436-.47.839-.601.139-.036.294-.065.466-.065zm2.8 2.142c.358 1.417 1.196 3.475 1.735 4.473.286.534.855 1.659 1.102 3.024.156-.005.33.018.513.064.646-1.671-.546-3.467-1.089-3.966-.22-.2-.232-.335-.123-.335.59.534 1.365 1.572 1.646 2.757.13.535.16 1.104.021 1.67.067.028.135.06.205.067 1.032.534 1.413.938 1.23 1.537v-.043c-.06-.003-.12 0-.18 0h-.016c.151-.467-.182-.825-1.065-1.224-.915-.4-1.646-.336-1.77.465-.008.043-.013.066-.018.135-.068.023-.139.053-.209.064-.43.268-.662.669-.793 1.187-.13.533-.17 1.156-.205 1.869v.003c-.02.334-.17.838-.319 1.35-1.5 1.072-3.58 1.538-5.348.334a2.645 2.645 0 00-.402-.533 1.45 1.45 0 00-.275-.333c.182 0 .338-.03.465-.067a.615.615 0 00.314-.334c.108-.267 0-.697-.345-1.163-.345-.467-.931-.995-1.788-1.521-.63-.4-.986-.87-1.15-1.396-.165-.534-.143-1.085-.015-1.645.245-1.07.873-2.11 1.274-2.763.107-.065.037.135-.408.974-.396.751-1.14 2.497-.122 3.854a8.123 8.123 0 01.647-2.876c.564-1.278 1.743-3.504 1.836-5.268.048.036.217.135.289.202.218.133.38.333.59.465.21.201.477.335.876.335.039.003.075.006.11.006.412 0 .73-.134.997-.268.29-.134.52-.334.74-.4h.005c.467-.135.835-.402 1.044-.7zm2.185 8.958c.037.6.343 1.245.882 1.377.588.134 1.434-.333 1.791-.765l.211-.01c.315-.007.577.01.847.268l.003.003c.208.199.305.53.391.876.085.4.154.78.409 1.066.486.527.645.906.636 1.14l.003-.007v.018l-.003-.012c-.015.262-.185.396-.498.595-.63.401-1.746.712-2.457 1.57-.618.737-1.37 1.14-2.036 1.191-.664.053-1.237-.2-1.574-.898l-.005-.003c-.21-.4-.12-1.025.056-1.69.176-.668.428-1.344.463-1.897.037-.714.076-1.335.195-1.814.12-.465.308-.797.641-.984l.045-.022zm-10.814.049h.01c.053 0 .105.005.157.014.376.055.706.333 1.023.752l.91 1.664.003.003c.243.533.754 1.064 1.189 1.637.434.598.77 1.131.729 1.57v.006c-.057.744-.48 1.148-1.125 1.294-.645.135-1.52.002-2.395-.464-.968-.536-2.118-.469-2.857-.602-.369-.066-.61-.2-.723-.4-.11-.2-.113-.602.123-1.23v-.004l.002-.003c.117-.334.03-.752-.027-1.118-.055-.401-.083-.71.043-.94.16-.334.396-.4.69-.533.294-.135.64-.202.915-.47h.002v-.002c.256-.268.445-.601.668-.838.19-.201.38-.336.663-.336zm7.159-9.074c-.435.201-.945.535-1.488.535-.542 0-.97-.267-1.28-.466-.154-.134-.28-.268-.373-.335-.164-.134-.144-.333-.074-.333.109.016.129.134.199.2.096.066.215.2.36.333.292.2.68.467 1.167.467.485 0 1.053-.267 1.398-.466.195-.135.445-.334.648-.467.156-.136.149-.267.279-.267.128.016.034.134-.147.332a8.097 8.097 0 01-.69.468zm-1.082-1.583V5.64c-.006-.02.013-.042.029-.05.074-.043.18-.027.26.004.063 0 .16.067.15.135-.006.049-.085.066-.135.066-.055 0-.092-.043-.141-.068-.052-.018-.146-.008-.163-.065zm-.551 0c-.02.058-.113.049-.166.066-.047.025-.086.068-.14.068-.05 0-.13-.02-.136-.068-.01-.066.088-.133.15-.133.08-.031.184-.047.259-.005.019.009.036.03.03.05v.02h.003z', '#FCC624'),
    'Git': ('M13.09 23.549a1.54 1.54 0 0 1-2.18 0L.451 13.089a1.54 1.54 0 0 1 0-2.179l7.191-7.19 2.733 2.733a1.85 1.85 0 0 0 .964 2.326v6.66a1.849 1.849 0 1 0 1.54 0V8.957l2.508 2.508a1.85 1.85 0 1 0 1.09-1.09l-2.634-2.634a1.85 1.85 0 0 0-2.378-2.377L8.73 2.63 10.91.451a1.54 1.54 0 0 1 2.179 0l10.459 10.46a1.54 1.54 0 0 1 0 2.179z', '#F05032'),
    'Bash': ('M21.038,4.9l-7.577-4.498C13.009,0.134,12.505,0,12,0c-0.505,0-1.009,0.134-1.462,0.403L2.961,4.9 C2.057,5.437,1.5,6.429,1.5,7.503v8.995c0,1.073,0.557,2.066,1.462,2.603l7.577,4.497C10.991,23.866,11.495,24,12,24 c0.505,0,1.009-0.134,1.461-0.402l7.577-4.497c0.904-0.537,1.462-1.529,1.462-2.603V7.503C22.5,6.429,21.943,5.437,21.038,4.9z M15.17,18.946l0.013,0.646c0.001,0.078-0.05,0.167-0.111,0.198l-0.383,0.22c-0.061,0.031-0.111-0.007-0.112-0.085L14.57,19.29 c-0.328,0.136-0.66,0.169-0.872,0.084c-0.04-0.016-0.057-0.075-0.041-0.142l0.139-0.584c0.011-0.046,0.036-0.092,0.069-0.121 c0.012-0.011,0.024-0.02,0.036-0.026c0.022-0.011,0.043-0.014,0.062-0.006c0.229,0.077,0.521,0.041,0.802-0.101 c0.357-0.181,0.596-0.545,0.592-0.907c-0.003-0.328-0.181-0.465-0.613-0.468c-0.55,0.001-1.064-0.107-1.072-0.917 c-0.007-0.667,0.34-1.361,0.889-1.8l-0.007-0.652c-0.001-0.08,0.048-0.168,0.111-0.2l0.37-0.236 c0.061-0.031,0.111,0.007,0.112,0.087l0.006,0.653c0.273-0.109,0.511-0.138,0.726-0.088c0.047,0.012,0.067,0.076,0.048,0.151 l-0.144,0.578c-0.011,0.044-0.036,0.088-0.065,0.116c-0.012,0.012-0.025,0.021-0.038,0.028c-0.019,0.01-0.038,0.013-0.057,0.009 c-0.098-0.022-0.332-0.073-0.699,0.113c-0.385,0.195-0.52,0.53-0.517,0.778c0.003,0.297,0.155,0.387,0.681,0.396 c0.7,0.012,1.003,0.318,1.01,1.023C16.105,17.747,15.736,18.491,15.17,18.946z M19.143,17.859c0,0.06-0.008,0.116-0.058,0.145 l-1.916,1.164c-0.05,0.029-0.09,0.004-0.09-0.056v-0.494c0-0.06,0.037-0.093,0.087-0.122l1.887-1.129 c0.05-0.029,0.09-0.004,0.09,0.056V17.859z M20.459,6.797l-7.168,4.427c-0.894,0.523-1.553,1.109-1.553,2.187v8.833 c0,0.645,0.26,1.063,0.66,1.184c-0.131,0.023-0.264,0.039-0.398,0.039c-0.42,0-0.833-0.114-1.197-0.33L3.226,18.64 c-0.741-0.44-1.201-1.261-1.201-2.142V7.503c0-0.881,0.46-1.702,1.201-2.142l7.577-4.498c0.363-0.216,0.777-0.33,1.197-0.33 c0.419,0,0.833,0.114,1.197,0.33l7.577,4.498c0.624,0.371,1.046,1.013,1.164,1.732C21.686,6.557,21.12,6.411,20.459,6.797z', '#4EAA25'),
    'Docker': ('M20.5 5A2.5 2.5 0 0 0 18 7.5 2.5 2.5 0 0 0 15.5 5H12v2a3 3 0 0 0 3 3h1.5v1.5H15A4.5 4.5 0 0 1 10.5 7V5H4a4 4 0 0 0-4 4v6a4 4 0 0 0 4 4h11a4 4 0 0 0 4-4v-5h2a3 3 0 0 0 3-3V5Z', '#2496ED'),
}

MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
M3 = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]


# ================================================================ données
def _get(url, token=None, data=None):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "profile-dashboard"}
    if token:
        h["Authorization"] = f"bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=20) as r:
        return json.load(r)


def fetch_days(token):
    if token:
        q = '''query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
               weeks{contributionDays{date contributionCount}}}}}}'''
        try:
            u = _get("https://api.github.com/graphql", token,
                     json.dumps({"query": q, "variables": {"u": USER}}).encode())["data"]["user"]
            return [(date.fromisoformat(d["date"]), d["contributionCount"])
                    for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]], True
        except Exception as exc:
            print(f"GraphQL indisponible ({exc}), repli sur la page publique")
    try:
        with urllib.request.urlopen(f"https://github.com/users/{USER}/contributions", timeout=20) as r:
            html = r.read().decode("utf-8", "replace")
        cells = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*?data-level="(\d)"', html)
        return sorted((date.fromisoformat(d), int(l)) for d, l in cells), False
    except Exception as exc:
        print(f"calendrier indisponible ({exc})")
        return [], False


def fetch_projects(token):
    """Commits, part des commits et dernier commit de chaque dépôt ; cases à cocher du README de Vigie."""
    out = {}
    if not token:
        return out
    parts = []
    for key, name in REPOS.items():
        parts.append(f'''{key}: repository(owner:"{USER}", name:"{name}") {{
          defaultBranchRef {{ target {{ ... on Commit {{
            all: history {{ totalCount }}
            last: history(first: 1) {{ nodes {{ committedDate messageHeadline }} }} }} }} }}
          readme: object(expression: "HEAD:README.md") {{ ... on Blob {{ text }} }} }}''')
    try:
        r = _get("https://api.github.com/graphql", token, json.dumps({"query": "query{" + " ".join(parts) + "}"}).encode())
        for key, repo in (r.get("data") or {}).items():
            if not repo or not repo.get("defaultBranchRef"):
                continue
            t = repo["defaultBranchRef"]["target"]
            last = t["last"]["nodes"][0] if t["last"]["nodes"] else None
            out[key] = {"total": t["all"]["totalCount"], 
                        "last": datetime.fromisoformat(last["committedDate"].replace("Z", "+00:00")).date() if last else None,
                        "msg": last["messageHeadline"] if last else ""}
            if key == "vigie" and repo.get("readme"):
                steps = re.findall(r"^\s*[-*] \[([ xX])\] (.+?)\s*$", repo["readme"]["text"], re.M)
                if steps:
                    out[key]["steps"] = [(txt, "fait" if mark.lower() == "x" else "à faire") for mark, txt in steps[:6]]
    except Exception as exc:
        print(f"projets indisponibles ({exc})")
    return out


def since(d, today):
    if not d:
        return ""
    n = (today - d).days
    if n <= 0:
        return "aujourd'hui"
    if n == 1:
        return "hier"
    if n < 45:
        return f"il y a {n} jours"
    return f"il y a {round(n / 30)} mois"


def fetch_weather():
    url = ("https://api.open-meteo.com/v1/forecast?latitude=49.4944&longitude=0.1079&timezone=Europe%2FParis"
           "&current=temperature_2m,weather_code,is_day,wind_speed_10m")
    try:
        c = _get(url)["current"]
        return {"temp": round(c["temperature_2m"]), "code": c["weather_code"], "day": bool(c["is_day"]), "wind": round(c["wind_speed_10m"])}
    except Exception as exc:
        print(f"météo indisponible ({exc})")
        return None


def condition(w):
    c = w["code"]
    if w.get("wind", 0) >= 50:
        return "tempête"
    for codes, name in [((95, 96, 99), "orage"), ((71, 73, 75, 77, 85, 86), "neige"),
                        ((51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82), "pluie"), ((45, 48), "brouillard"),
                        ((2, 3), "nuageux"), ((0, 1), "dégagé")]:
        if c in codes:
            return name
    return "nuageux"


def demo(today):
    random.seed(8)
    days = []
    for k in range(371):
        d = today - timedelta(days=370 - k)
        p = 0.75 if d >= date(2026, 11, 20) else (0.35 if d >= date(2026, 9, 1) else 0.1)
        days.append((d, random.choice([1, 2, 3, 5, 8]) if random.random() < p else 0))
    return days, {"temp": 7, "code": 61, "day": True, "wind": 24}


def demo_projects(today):
    return {"rugby": {"total": 214, "mine": 136, "last": today - timedelta(days=3), "msg": "Mise à jour du README"},
            "moteur": {"total": 61, "mine": 35, "last": today - timedelta(days=9), "msg": "Bannière du projet"},
            "vigie": {"total": 12, "mine": 12, "last": today - timedelta(days=1), "msg": "Vérification HTTP planifiée",
                      "steps": [("Moteur de vérification HTTP", "fait"), ("API et tableau de bord", "à faire"),
                                ("Pipeline CI/CD sécurisé", "à faire"), ("Déploiement Docker sur Azure", "à faire")]}}


# ================================================================ briques
CSS = """
.rise{animation:rise .9s cubic-bezier(.2,.8,.2,1) backwards}
@keyframes rise{from{opacity:0;transform:translateY(14px)}}
.fade{animation:fade 1s ease-out backwards}
@keyframes fade{from{opacity:0}}
.pulse{animation:pulse 2s ease-in-out infinite}
@keyframes pulse{50%{opacity:.25}}
.ring{transform-box:fill-box;transform-origin:center;animation:ring 2.2s ease-out infinite}
@keyframes ring{from{opacity:.7;transform:scale(1)}to{opacity:0;transform:scale(3)}}
.grow{transform-box:fill-box;transform-origin:bottom;animation:grow 1.1s cubic-bezier(.2,.8,.2,1) backwards}
@keyframes grow{from{transform:scaleY(0)}}
.growx{transform-box:fill-box;transform-origin:left;animation:growx 1.5s cubic-bezier(.2,.8,.2,1) backwards}
@keyframes growx{from{transform:scaleX(0)}}
.draw{stroke-dasharray:2000;stroke-dashoffset:2000;animation:draw 2.4s cubic-bezier(.3,.7,.2,1) forwards}
@keyframes draw{to{stroke-dashoffset:0}}
"""


class Canvas:
    def __init__(self, th, h):
        self.th, self.h, self.o, self.n = th, h, [], 0

    def add(self, s):
        self.o.append(s)

    def t(self, x, y, s, c=None, size=13, w="400", fam=SANS, anchor="start", cls="", delay=None, ls=None):
        a = f' class="{cls}"' if cls else ""
        if delay is not None:
            a += f' style="animation-delay:{delay:.2f}s"'
        if ls:
            a += f' letter-spacing="{ls}"'
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" font-weight="{w}" '
                 f'fill="{c or self.th["fg"]}" text-anchor="{anchor}"{a}>{s}</text>')

    def tile(self, x, y, w, h, label=None, glow=False):
        th = self.th
        self.n += 1
        if th.get("plain"):
            rx = th.get("rx", 6)
            self.add(f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="{th["tile"]}" stroke="{th["edge"]}"/>')
            if label:
                self.t(x + 16, y + 27, LABELS.get(label, label), th["fg"], 14, "600")
            return
        gid = f"g{self.n}"
        self.add(f'<defs><clipPath id="c{gid}"><rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" rx="13"/></clipPath>'
                 f'<radialGradient id="{gid}" cx="88%" cy="0%" r="{95 if "tileglow" in th else 75}%"><stop offset="0" stop-color="{th["glow"]}" stop-opacity="{.30 if glow else th.get("tileglow", .07)}"/>'
                 f'<stop offset=".6" stop-color="{th["glow2"]}" stop-opacity="{.06 if glow else 0}"/><stop offset="1" stop-color="{th["tile"]}" stop-opacity="0"/></radialGradient></defs>')
        stroke = "url(#bord)" if th.get("grad") else th["edge"]
        self.add(f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="14" fill="{th["tile"]}" stroke="{stroke}"/>')
        self.add(f'<g clip-path="url(#c{gid})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{gid})"/>'
                 + (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#dots)"/>' if glow else "")
                 + (f'<rect x="{x - 160}" y="{y}" width="160" height="{h}" fill="url(#sheen)"><animateTransform attributeName="transform" '
                    f'type="translate" values="0 0;{w + 320} 0;{w + 320} 0" keyTimes="0;.35;1" dur="9s" begin="{1 + self.n * .6:.1f}s" repeatCount="indefinite"/></rect>'
                    if th.get("grad") else "") + '</g>')
        if label:
            self.t(x + 18, y + 28, label, th["dim"], 11, "600", MONO, ls=".07em")

    def live(self, x, y, txt="LIVE"):
        if self.th.get("plain"):
            self.add(f'<circle cx="{x - 118}" cy="{y - 3}" r="3" fill="{self.th["acc"]}" class="pulse"/>')
            self.t(x, y + 1, "mise à jour auto", self.th["mut"], 11.5, anchor="end")
            return
        a = self.th["acc"]
        w = len(txt) * 7 + 14
        self.add(f'<rect x="{x - w}" y="{y - 11}" width="{w}" height="16" rx="5" fill="{a}" fill-opacity=".12" stroke="{a}" stroke-opacity=".45"/>')
        self.t(x - w / 2, y + 1, txt, a, 9.5, "700", MONO, "middle", ls=".08em")

    def chip(self, x, y, name, dashed=False, hl=False):
        th = self.th
        if th.get("plain"):
            wpx = len(name) * 6.9 + 20
            if dashed:
                self.add(f'<rect x="{x:.1f}" y="{y - 13}" width="{wpx:.1f}" height="22" rx="11" fill="none" stroke="{th["edge"]}" stroke-dasharray="3 3"/>')
                self.t(x + wpx / 2, y + 2, name, th["dim"], 12, "500", anchor="middle")
            else:
                self.add(f'<rect x="{x:.1f}" y="{y - 13}" width="{wpx:.1f}" height="22" rx="11" fill="{th["chipbg"]}"/>')
                self.t(x + wpx / 2, y + 2, name, "#4493f8", 12, "500", anchor="middle")
            return wpx
        wpx = len(name) * 7 + 20
        dash = ' stroke-dasharray="3 3"' if dashed else ""
        stroke = th["acc"] if hl else th["edge"]
        self.add(f'<rect x="{x:.1f}" y="{y - 14}" width="{wpx:.1f}" height="24" rx="12" fill="{th["chipbg"]}" stroke="{stroke}"{dash}/>')
        self.t(x + wpx / 2, y + 2, name, th["dim"] if dashed else "#c9d1d9", 11.5, anchor="middle")
        return wpx

    def svg(self, aria):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {self.h}" width="{W}" height="{self.h}" role="img" aria-label="{aria}">'
                f'<style>{CSS}</style><defs><pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">'
                f'<circle cx="1" cy="1" r="1" fill="#ffffff" fill-opacity=".05"/></pattern>{self.grad_defs()}</defs>{"".join(self.o)}</svg>')

    @property
    def accf(self):  # remplissage des chiffres clés
        if self.th.get("plain"):
            return self.th["fg"]
        return "url(#acg)" if self.th.get("grad") else self.th["acc"]

    def grad_defs(self):
        th = self.th
        if th.get("plain"):
            return f'<linearGradient id="acg"><stop offset="0" stop-color="{th["acc"]}"/><stop offset="1" stop-color="{th["acc"]}"/></linearGradient>'
        if not th.get("grad"):
            return ""
        return (f'<linearGradient id="acg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{th["acc"]}"/><stop offset="1" stop-color="{th["acc3"]}"/></linearGradient>'
                f'<linearGradient id="bord" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{th["acc"]}" stop-opacity=".55"/>'
                f'<stop offset=".35" stop-color="{th["edge"]}"/><stop offset=".75" stop-color="{th["edge"]}"/><stop offset="1" stop-color="{th["acc3"]}" stop-opacity=".45"/></linearGradient>'
                '<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                '<stop offset=".5" stop-color="#fff" stop-opacity=".045"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')


def shade(hexc, f):
    r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v * f))) for v in (r, g, b))


# ================================================================ 1. hero
def hero(th):
    if th.get("plain"):
        h = 150
        c = Canvas(th, h)
        c.tile(0, 0, W, h)
        # colonne gauche : nom, puis formation / ce que je fais / objectif
        c.t(26, 50, "Souhail Hassini", th["fg"], 32, "600", cls="rise")
        left = [("Formation", "L3 Informatique · Université Le Havre Normandie", False),
                ("Compétences", "SQL et SGBD · C système et réseau · Linux · génie logiciel et tests", False),
                ("Objectif", "ingénieur DevOps, cloud et cybersécurité", True)]
        for k, (lab, val, hl) in enumerate(left):
            y = 82 + k * 25
            c.t(27, y, lab, th["mut"], 12.5)
            c.t(122, y, val, "#c9d1d9", 13.5, cls="fade", delay=.3 + k * .1)
        # colonne droite : informations pratiques
        c.add(f'<line x1="640" y1="24" x2="640" y2="{h - 24}" stroke="{th["edge"]}"/>')
        rows = [("Stage", "28/06 → 28/08/2027", True), ("Alternance", "Master, dès sept. 2027", False),
                ("Mobilité", "partout en France", False), ("Langues", "français et anglais courants, pro", False)]
        for k, (lab, val, hl) in enumerate(rows):
            y = 44 + k * 27
            c.t(664, y, lab, th["mut"], 12.5)
            if hl:
                c.add(f'<circle cx="752" cy="{y - 4.5}" r="3.5" fill="#3fb950"/><circle cx="752" cy="{y - 4.5}" r="3.5" fill="#3fb950" class="ring"/>')
                c.t(762, y, val, "#3fb950", 13, "600")
            else:
                c.t(762, y, val, th["fg"], 13, "500")
        return c.svg("Souhail Hassini, étudiant en L3 Informatique, disponible pour un stage du 28 juin au 28 août 2027 "
                     "et une alternance en Master dès septembre 2027.")
    c = Canvas(th, 136)
    c.tile(0, 0, W, 136, glow=True)
    if th.get("grad"):
        c.add(f'<defs><clipPath id="hclip"><rect x="1" y="1" width="{W - 2}" height="134" rx="13"/></clipPath>'
              f'<radialGradient id="aur1"><stop offset="0" stop-color="{th["acc"]}" stop-opacity=".22"/><stop offset="1" stop-color="{th["acc"]}" stop-opacity="0"/></radialGradient>'
              f'<radialGradient id="aur2"><stop offset="0" stop-color="{th["acc3"]}" stop-opacity=".18"/><stop offset="1" stop-color="{th["acc3"]}" stop-opacity="0"/></radialGradient></defs>'
              f'<g clip-path="url(#hclip)"><ellipse cx="760" cy="10" rx="260" ry="120" fill="url(#aur1)"><animateTransform attributeName="transform" type="translate" '
              f'values="0 0;-120 20;0 0" dur="14s" repeatCount="indefinite"/></ellipse>'
              f'<ellipse cx="900" cy="120" rx="220" ry="100" fill="url(#aur2)"><animateTransform attributeName="transform" type="translate" '
              f'values="0 0;-160 -30;0 0" dur="18s" repeatCount="indefinite"/></ellipse></g>')
        c.add('<rect x="30" y="72" width="64" height="3" rx="1.5" fill="url(#acg)" class="growx" style="animation-delay:.5s"/>')
    c.t(28, 62, "Souhail Hassini", th["fg"], 38, "700", cls="rise", ls="-.01em")
    c.t(29, 94 if th.get("grad") else 88, "Étudiant en L3 Informatique · Des systèmes fiables, du code à l'infrastructure", th["dim"], 14.5, cls="fade", delay=.25)
    a = th["acc"]
    c.add(f'<rect x="28" y="102" width="212" height="24" rx="12" fill="{a}" fill-opacity=".12" stroke="{a}" stroke-opacity=".5"/>')
    c.add(f'<circle cx="43" cy="114" r="3.5" fill="{a}"/><circle cx="43" cy="114" r="3.5" fill="{a}" class="ring"/>')
    c.t(54, 118, "Stage · 28/06 – 28/08/2027", th["acc2"], 12, "600")
    c.add(f'<rect x="248" y="102" width="200" height="24" rx="12" fill="{th["chipbg"]}" stroke="{th["edge"]}"/>')
    c.t(348, 118, "Alternance Master · sept. 2027", "#c9d1d9", 12, anchor="middle")
    c.add(f'<circle cx="{W - 212}" cy="30" r="4" fill="{a}" class="pulse"/>')
    c.t(W - 200, 34, "DISPONIBLE POUR UN STAGE", a, 11, "700", MONO, ls=".08em")
    return c.svg("Souhail Hassini, étudiant en L3 Informatique, disponible pour un stage du 28 juin au 28 août 2027 "
                 "et une alternance en Master dès septembre 2027.")


# ================================================================ 2. ligne 1
def months_of(days, today):
    res = []
    y, m = today.year, today.month
    for k in range(11, -1, -1):
        mm, yy = m - k, y
        while mm <= 0:
            mm += 12
            yy -= 1
        res.append(((yy, mm), sum(n for d, n in days if (d.year, d.month) == (yy, mm) and d <= today)))
    return res


def contrib_bars3d(c, x0, y0, w, h, months):
    th = c.th
    mx = max([v for _, v in months] + [1])
    n = len(months)
    slot = w / n
    bw, dep = slot * .56, 7
    base = y0 + h
    for i, ((yy, mm), v) in enumerate(months):
        bh = 3 if v == 0 else 6 + (h - 14) * v / mx
        x = x0 + i * slot + (slot - bw - dep) / 2
        cur = i == n - 1
        col = th["acc"] if not cur else shade(th["acc"], .75)
        g = f'<g class="grow" style="animation-delay:{.15 + i * .06:.2f}s">'
        g += f'<polygon points="{x + bw},{base - bh} {x + bw + dep},{base - bh - dep * .6} {x + bw + dep},{base - dep * .6} {x + bw},{base}" fill="{shade(col, .55)}"/>'
        g += f'<polygon points="{x},{base - bh} {x + dep},{base - bh - dep * .6} {x + bw + dep},{base - bh - dep * .6} {x + bw},{base - bh}" fill="{shade(col, 1.25)}"/>'
        g += f'<rect x="{x:.1f}" y="{base - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" fill-opacity="{1 if v else .5}"/></g>'
        c.add(g)
        c.t(x + bw / 2, base + 16, M3[mm - 1], th["mut"], 10, anchor="middle")


def contrib_line(c, x0, y0, w, h, months):
    th = c.th
    mx = max([v for _, v in months] + [1])
    P = [(x0 + i * w / (len(months) - 1), y0 + h - (h - 8) * v / mx) for i, (_, v) in enumerate(months)]
    d = f"M{P[0][0]:.1f},{P[0][1]:.1f}"
    for (a1, b1), (a2, b2) in zip(P, P[1:]):
        m = (a1 + a2) / 2
        d += f" C{m:.1f},{b1:.1f} {m:.1f},{b2:.1f} {a2:.1f},{b2:.1f}"
    c.n += 1
    gid = f"la{c.n}"
    c.add(f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{th["acc"]}" stop-opacity=".35"/>'
          f'<stop offset="1" stop-color="{th["acc"]}" stop-opacity="0"/></linearGradient></defs>')
    c.add(f'<path d="{d} L{P[-1][0]:.1f},{y0 + h} L{P[0][0]:.1f},{y0 + h}Z" fill="url(#{gid})" class="fade" style="animation-delay:.6s"/>')
    c.add(f'<path d="{d}" fill="none" stroke="{th["acc"]}" stroke-width="2.2" class="draw"/>')
    c.add(f'<circle cx="{P[-1][0]:.1f}" cy="{P[-1][1]:.1f}" r="4" fill="{th["acc"]}"/><circle cx="{P[-1][0]:.1f}" cy="{P[-1][1]:.1f}" r="4" fill="{th["acc"]}" class="ring"/>')
    for i, ((yy, mm), _) in enumerate(months):
        c.t(P[i][0], y0 + h + 16, M3[mm - 1], th["mut"], 10, anchor="middle")


def contrib_grid(c, x0, y0, w, h, days, today, exact):
    th = c.th
    weeks = 27
    start = today - timedelta(days=today.weekday() + 7 * (weeks - 1))
    grid = dict(days)
    mx = max([n for d, n in days if d >= start] + [1])
    gap = 3
    s = min((w - gap * (weeks - 1)) / weeks, (h - gap * 6) / 7)
    gw = weeks * s + (weeks - 1) * gap
    xs = x0 + (w - gw) / 2
    empty = shade(th["tile"], 1.9)
    for i in range(weeks):
        for j in range(7):
            d = start + timedelta(days=7 * i + j)
            if d > today:
                continue
            n = grid.get(d, 0)
            lvl = (0 if n == 0 else min(4, 1 + int(3.999 * n / mx))) if exact else n
            op = [0, .35, .55, .78, 1][lvl]
            fill = th["acc"] if lvl else empty
            extra = ' class="pulse"' if d == today else f' class="fade" style="animation-delay:{.1 + i * .035:.2f}s"'
            c.add(f'<rect x="{xs + i * (s + gap):.1f}" y="{y0 + j * (s + gap):.1f}" width="{s:.1f}" height="{s:.1f}" rx="2.5" '
                  f'fill="{fill}" fill-opacity="{op if lvl else 1}"{extra}/>')


def contrib_ribbon(c, x0, y0, w, h, days, today, exact):
    th = c.th
    weeks = 26
    start = today - timedelta(days=today.weekday() + 7 * (weeks - 1))
    grid = dict(days)
    vals = [sum(grid.get(start + timedelta(days=7 * i + j), 0) for j in range(7)) for i in range(weeks)]
    mx = max(vals + [1])
    ch = h - 34
    P = [(x0 + i * w / (weeks - 1), y0 + ch - (ch - 6) * v / mx) for i, v in enumerate(vals)]
    d = f"M{P[0][0]:.1f},{P[0][1]:.1f}"
    for (a1, b1), (a2, b2) in zip(P, P[1:]):
        m = (a1 + a2) / 2
        d += f" C{m:.1f},{b1:.1f} {m:.1f},{b2:.1f} {a2:.1f},{b2:.1f}"
    c.add(f'<defs><linearGradient id="rib" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{th["acc3"]}" stop-opacity=".28"/>'
          f'<stop offset="1" stop-color="{th["acc"]}" stop-opacity="0"/></linearGradient></defs>')
    c.add(f'<path d="{d} L{P[-1][0]:.1f},{y0 + ch} L{P[0][0]:.1f},{y0 + ch}Z" fill="url(#rib)" class="fade" style="animation-delay:.8s"/>')
    c.add(f'<path d="{d}" fill="none" stroke="url(#acg)" stroke-width="{2 if th.get("plain") else 2.4}" stroke-linecap="round" class="draw"/>')
    ex, ey = P[-1]
    c.add(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="{th["acc3"]}"/><circle cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="{th["acc3"]}" class="ring"/>')
    # bande de chaleur : une case par semaine
    cw = w / weeks
    for i, v in enumerate(vals):
        lvl = 0 if v == 0 else min(4, 1 + int(3.999 * v / mx))
        op = [0, .3, .5, .75, 1][lvl]
        fill = "url(#acg)" if lvl else shade(th["tile"], 2.0)
        if th.get("scale"):
            fill, op = th["scale"][lvl], 1
        c.add(f'<rect x="{x0 + i * cw + 1:.1f}" y="{y0 + h - 18}" width="{cw - 3:.1f}" height="12" rx="3" fill="{fill}" '
              f'fill-opacity="{op if lvl else 1}" class="fade" style="animation-delay:{.2 + i * .04:.2f}s"/>')
    f = SANS if th.get("plain") else MONO
    c.t(x0, y0 + h + 6, f"il y a {weeks} semaines", th["mut"], 10.5, fam=f)
    c.t(x0 + w, y0 + h + 6, "cette semaine", th["mut"], 10.5, fam=f, anchor="end")


def ligne1(th, days, exact, today):
    h = 206
    c = Canvas(th, h)
    months = months_of(days, today)
    total = sum(n for d, n in days if today - timedelta(days=365) < d <= today)
    # contributions
    c.tile(0, 0, 440, h, "CONTRIBUTIONS")
    c.live(422, 26)
    if exact:
        c.t(18, 54, f'{total} <tspan font-size="12" font-weight="400" fill="{th["dim"]}">contributions sur 12 mois</tspan>', th["fg"], 20, "700", cls="fade")
    else:
        c.t(18, 54, "Mon activité sur 12 mois", th["fg"], 16, "600")
    if th["contrib"] == "ribbon":
        contrib_ribbon(c, 18, 68, 404, 124, days, today, exact)
    elif th["contrib"] == "bars3d":
        contrib_bars3d(c, 20, 70, 400, 104, months)
    elif th["contrib"] == "line":
        contrib_line(c, 24, 74, 392, 100, months)
    else:
        contrib_grid(c, 18, 72, 404, 118, days, today, exact)
    # moteur distribué
    X = 454
    c.tile(X, 0, 266, h, "MOTEUR DISTRIBUÉ · C")
    c.t(X + 16, 60, f'7:30 <tspan fill="{th["dim"]}">→</tspan> 110 s', c.accf, 28, "700", cls="fade", delay=.3)
    c.t(X + 16, 82, "Rendu réparti sur plusieurs machines", th["dim"], 12)
    c.add(f'<line x1="{X + 16}" y1="{174}" x2="{X + 250}" y2="{174}" stroke="{th["edge"]}" stroke-opacity=".7"/>')
    c.t(X + 16, 190, f'12 cœurs <tspan fill="{th["dim"]}" font-weight="400">· TCP · pannes gérées</tspan>', th["fg"], 13, "600")
    mx_, my_ = X + 26, 128
    c.add(f'<rect x="{mx_}" y="{my_ - 13}" width="58" height="26" rx="6" fill="none" stroke="{th["edge"]}" stroke-width="1.4"/>')
    c.t(mx_ + 29, my_ + 4, "master", th["dim"], 10.5, fam=MONO, anchor="middle")
    for k in range(3):
        ny = my_ - 26 + k * 26
        nx = X + 168
        path = f"M{mx_ + 58},{my_} C{mx_ + 86},{my_} {nx - 30},{ny} {nx},{ny}"
        c.add(f'<path d="{path}" fill="none" stroke="{th["edge"]}" stroke-width="1.4"/>')
        c.add(f'<circle r="2.6" fill="{th["acc"]}"><animateMotion dur="2s" begin="{k * .5:.1f}s" repeatCount="indefinite" path="{path}"/></circle>')
        c.add(f'<rect x="{nx}" y="{ny - 12}" width="74" height="24" rx="6" fill="none" stroke="{th["edge"]}" stroke-width="1.4"/>')
        c.t(nx + 37, ny + 4, f"nœud {k + 1}", th["dim"], 10.5, fam=MONO, anchor="middle")
    # base rugby : ce que chaque SGBD implémente
    X = 734
    c.tile(X, 0, 266, h, "BASE RUGBY · SQL")
    c.t(X + 16, 60, "8 tables · 3 SGBD", c.accf if th.get("grad") else th["fg"], 20, "700", cls="fade", delay=.3)
    cols = ["Tables", "Vues", "Procéd.", "Triggers"]
    rows = [("PostgreSQL", [1, 1, 1, 1]), ("MySQL", [1, 1, 0, 0]), ("Oracle", [1, 1, 1, 1])]
    cx0, cw = X + 96, 40
    for j, cn in enumerate(cols):
        c.t(cx0 + j * cw + cw / 2, 88, cn, th["mut"], 10, anchor="middle")
    for i, (rn, vals) in enumerate(rows):
        y = 112 + i * 24
        c.add(f'<line x1="{X + 16}" y1="{y - 16}" x2="{X + 250}" y2="{y - 16}" stroke="{th["edge"]}" stroke-opacity=".7"/>')
        c.t(X + 16, y + 1, rn, "#c9d1d9", 12, "500")
        for j, v in enumerate(vals):
            px = cx0 + j * cw + cw / 2
            if v:
                c.add(f'<circle cx="{px}" cy="{y - 3}" r="5" fill="{th["acc"]}" class="rise" style="animation-delay:{.4 + (i * 4 + j) * .07:.2f}s"/>')
            else:
                c.add(f'<circle cx="{px}" cy="{y - 3}" r="4.5" fill="none" stroke="{th["mut"]}" stroke-width="1.3"/>')
    c.add(f'<line x1="{X + 16}" y1="{112 + 3 * 24 - 16}" x2="{X + 250}" y2="{112 + 3 * 24 - 16}" stroke="{th["edge"]}" stroke-opacity=".7"/>')
    c.t(X + 16, 190, f'17 149 lignes <tspan fill="{th["dim"]}" font-weight="400">· 10 éditions · BCNF</tspan>', th["fg"], 13, "600")
    return c.svg(f"{total} contributions GitHub sur 12 mois. Moteur de calcul distribué en C : de 7 min 30 à 110 secondes. "
                 "Base de données de rugby : 8 tables, 17 149 lignes, PostgreSQL et Oracle jusqu'aux triggers, MySQL jusqu'aux vues.")


# ================================================================ 3. ligne 2
def ligne2(th, weather, pdata, today):
    h = 196
    c = Canvas(th, h)
    c.tile(0, 0, 440, h, "EN CONSTRUCTION · VIGIE")
    info = pdata.get("vigie") or {}
    steps = info.get("steps") or VIGIE
    if info.get("steps"):  # première case non cochée = étape en cours
        steps = [list(x) for x in steps]
        for st in steps:
            if st[1] != "fait":
                st[1] = "en cours"
                break
    if info.get("last"):
        c.t(18, 48, f'Supervision de sites web · mise à jour {since(info["last"], today)}', th["dim"], 12)
    else:
        c.t(18, 48, "Supervision de sites web, pratiques DevSecOps", th["dim"], 12)
    for k, (step, st) in enumerate(steps[:5]):
        y = 76 + k * 22
        bx, by = 408, y - 11  # case à droite, texte à gauche
        if st == "fait":  # case cochée, style liste de tâches GitHub
            c.add(f'<g class="rise" style="animation-delay:{.2 + k * .12:.2f}s"><rect x="{bx}" y="{by}" width="14" height="14" rx="3" fill="#1f6feb"/>'
                  f'<path d="M{bx + 3.5},{by + 7.2} l2.4,2.4 l4.6,-5" stroke="#fff" stroke-width="1.7" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')
            c.t(20, y, step[:48], th["dim"], 12.5)
        else:
            c.add(f'<rect x="{bx + .5}" y="{by + .5}" width="13" height="13" rx="3" fill="{th["tile"]}" stroke="{"#4493f8" if st == "en cours" else th["mut"]}" stroke-width="1.3"'
                  + ('><animate attributeName="stroke-opacity" values="1;.3;1" dur="1.8s" repeatCount="indefinite"/></rect>' if st == "en cours" else '/>'))
            c.t(20, y, step[:48], th["fg"] if st == "en cours" else "#c9d1d9", 12.5, "600" if st == "en cours" else "400")
    done = sum(1 for _, st in steps if st == "fait")
    pct = done / len(steps) if steps else 0
    c.add(f'<rect x="18" y="{h - 22}" width="340" height="6" rx="3" fill="#151b23"/>')
    c.add(f'<rect x="18" y="{h - 22}" width="{max(340 * pct, 6):.0f}" height="6" rx="3" fill="#2ea043" class="growx"/>')
    c.t(422, h - 15, f"{round(100 * pct)} % terminé", th["dim"], 11.5, anchor="end")
    # stack
    X = 454
    c.tile(X, 0, 266, h, "STACK")
    def logo(x, y, name, learning=False, d=0.0):
        th_ = th
        box = (f'<rect x="{x + .5}" y="{y + .5}" width="41" height="41" rx="8" fill="#151b23" stroke="{th_["edge"]}"'
               + (' stroke-dasharray="3 3"' if learning else "") + '/>')
        if name in LOGOS:
            path, col = LOGOS[name]
            if name == "C":
                col = "#A8B9CC"
            icon = f'<g transform="translate({x + 9} {y + 9}) scale(1)"><path d="{path}" fill="{col}"/></g>'
        else:  # Azure : pas de logo libre, monogramme
            icon = f'<text x="{x + 21}" y="{y + 27}" font-family="{SANS}" font-size="15" font-weight="700" fill="#0089D6" text-anchor="middle">Az</text>'
        c.add(f'<g class="rise" style="animation-delay:{d:.2f}s"{" opacity=\".75\"" if learning else ""}>{box}{icon}</g>')
        c.t(x + 21, y + 56, name, th_["dim"] if not learning else th_["mut"], 10.5, anchor="middle")
    names = [("PostgreSQL", False), ("C", False), ("Java", False), ("Python", False),
             ("Linux", False), ("Git", False), ("Docker", True), ("Azure", True)]
    for k, (nm, learning) in enumerate(names):
        col, row = k % 4, k // 4
        logo(X + 24 + col * 58, 42 + row * 66, nm, learning, .1 + k * .06)
    c.t(X + 250, 27, "pointillés : en apprentissage", th["mut"], 10.5, anchor="end")
    # ce que je recherche
    X = 734
    c.tile(X, 0, 266, h, "Ce que je recherche")
    items = [("Stage", "28/06 → 28/08/2027"), ("Alternance Master", "dès septembre 2027"),
             ("Domaines", "DevOps · cloud · cybersécurité"), ("Mobilité", "partout en France")]
    for k, (a_, b_) in enumerate(items):
        y = 66 + k * 34
        c.add(f'<circle cx="{X + 22}" cy="{y - 4}" r="3" fill="{th["acc"]}"/>')
        c.t(X + 34, y, a_, th["fg"], 12.5, "600")
        c.t(X + 34, y + 14, b_, th["dim"], 11.5)
    return c.svg("Projet Vigie en construction : " + ", ".join(f"{s_} ({st})" for s_, st in steps)
                 + ". Stack : PostgreSQL, C, Java, Python, Linux, Git ; en apprentissage : Docker, Azure."
                 + ". Recherche : stage du 28/06 au 28/08/2027, alternance en Master dès septembre 2027, DevOps, cloud et cybersécurité, mobile partout en France.")


# ================================================================ 4. feuille de route
def roadmap(th, today, pdata=None):
    """Feuille de route façon graphe git : main + branches vigie et certifications."""
    pdata = pdata or {}
    h = 200
    c = Canvas(th, h)
    c.tile(0, 0, W, h, "FEUILLE DE ROUTE 2027")
    c.t(W - 18, 27, f'Cap : <tspan fill="{th["fg"]}" font-weight="600">ingénieur DevOps, cloud et cybersécurité</tspan>', th["dim"], 13, anchor="end")
    anchors = [(date(2027, 1, 1), 150), (date(2027, 2, 28), 470), (date(2027, 6, 28), 720), (date(2027, 8, 28), 840), (date(2027, 9, 30), 960)]
    def X(d):
        for (d1, x1), (d2, x2) in zip(anchors, anchors[1:]):
            if d <= d2:
                return x1 + (x2 - x1) * max(0, (d - d1).days) / max(1, (d2 - d1).days)
        return anchors[-1][1]
    MAIN, VIG, CER = "#8b949e", "#4493f8", "#a371f7"
    yM, yV, yC = 116, 74, 158
    tx = X(today)
    c.add(f'<defs><clipPath id="past"><rect x="0" y="0" width="{tx:.0f}" height="{h}" class="growx"/></clipPath></defs>')
    def lane(d_path, col):
        c.add(f'<path d="{d_path}" fill="none" stroke="{col}" stroke-width="2" stroke-opacity=".35" stroke-dasharray="4 4"/>')
        c.add(f'<path d="{d_path}" fill="none" stroke="{col}" stroke-width="2.2" clip-path="url(#past)"/>')
    # branches
    xv0, xv1 = X(date(2027, 1, 4)), X(date(2027, 2, 28))
    xc0, xc1 = X(date(2027, 1, 5)), X(date(2027, 1, 31))
    lane(f"M130,{yM} H{W - 40}", MAIN)
    lane(f"M{xv0:.0f},{yM} C{xv0 + 24:.0f},{yM} {xv0 + 16:.0f},{yV} {xv0 + 40:.0f},{yV} H{xv1 - 40:.0f} C{xv1 - 16:.0f},{yV} {xv1 - 24:.0f},{yM} {xv1:.0f},{yM}", VIG)
    lane(f"M{xc0:.0f},{yM} C{xc0 + 24:.0f},{yM} {xc0 + 16:.0f},{yC} {xc0 + 40:.0f},{yC} H{xc1 - 40:.0f} C{xc1 - 16:.0f},{yC} {xc1 - 24:.0f},{yM} {xc1:.0f},{yM}", CER)
    def commit(x, y, col, state, label=None, above=True, delay=0.0):
        if state == "fait":
            c.add(f'<circle cx="{x:.0f}" cy="{y}" r="6" fill="{col}" stroke="{th["tile"]}" stroke-width="2" class="rise" style="animation-delay:{delay:.2f}s"/>')
        elif state == "en cours":
            c.add(f'<circle cx="{x:.0f}" cy="{y}" r="6" fill="{col}" class="ring"/><circle cx="{x:.0f}" cy="{y}" r="6" fill="{th["tile"]}" stroke="{col}" stroke-width="2.4"/>')
        else:
            c.add(f'<circle cx="{x:.0f}" cy="{y}" r="5.5" fill="{th["tile"]}" stroke="{col}" stroke-opacity=".6" stroke-width="1.6"/>')
        if label:
            c.t(x, y - 14 if above else y + 22, label, th["fg"] if state != "à venir" else th["dim"], 11.5, "500", anchor="middle")
    def branch_tag(x, y, name, col):
        w = len(name) * 6.6 + 14
        c.add(f'<rect x="{x:.0f}" y="{y - 10}" width="{w}" height="18" rx="9" fill="{col}" fill-opacity=".15" stroke="{col}" stroke-opacity=".5"/>')
        c.t(x + w / 2, y + 3, name, col, 10.5, "600", MONO, "middle")
    # vigie : commits = étapes
    info = pdata.get("vigie") or {}
    steps = [list(x) for x in (info.get("steps") or VIGIE)]
    for st in steps:
        if st[1] != "fait":
            st[1] = "en cours"
            break
    short = {n_: s_ for (n_, _), s_ in zip(VIGIE, ["Vérif. HTTP", "API", "CI/CD", "Azure"])}
    n = len(steps)
    for k, (name, st) in enumerate(steps):
        x = xv0 + 80 + (xv1 - xv0 - 150) * k / max(1, n - 1)
        lab = short.get(name) or " ".join(name.split()[:2])[:14]
        commit(x, yV, VIG, st, lab, True, .3 + k * .12)
    branch_tag(18, yV, "vigie", VIG)
    # certifications
    cert_state = "fait" if today > date(2027, 1, 31) else ("en cours" if today >= date(2027, 1, 5) else "à venir")
    for k in range(4):
        x = xc0 + 44 + (xc1 - xc0 - 74) * k / 3
        commit(x, yC, CER, "fait" if cert_state == "fait" else ("en cours" if cert_state == "en cours" and k == 0 else "à venir"), None, delay=.3 + k * .1)
    c.t(xc0 - 6, yC + 24, "4 certifications", th["fg"] if cert_state != "à venir" else th["dim"], 11.5, "500", anchor="start")
    branch_tag(18, yC, "certifications", CER)
    # main
    def st_of(d):
        return "fait" if today >= d else "à venir"
    commit(130, yM, MAIN, "fait")
    branch_tag(18, yM, "main", MAIN)
    commit(xv1, yM, MAIN, st_of(date(2027, 2, 28)), "Vigie en ligne", False)
    commit(X(date(2027, 4, 15)), yM, MAIN, st_of(date(2027, 4, 15)), "Candidatures Master", True)
    commit(X(date(2027, 6, 28)), yM, MAIN, st_of(date(2027, 6, 28)), "Début du stage", False)
    commit(X(date(2027, 8, 28)), yM, MAIN, st_of(date(2027, 8, 28)), "Fin du stage", False)
    xm = W - 40
    commit(xm, yM, "#3fb950", st_of(date(2027, 9, 1)))
    c.t(xm + 6, yM - 14, "Master en alternance", th["fg"], 12, "600", anchor="end")
    c.add(f'<rect x="{xm - 60}" y="{yM + 11}" width="66" height="18" rx="9" fill="#238636" fill-opacity=".2" stroke="#2ea043"/>')
    c.t(xm - 27, yM + 24, "sept. 2027", "#3fb950", 10.5, "600", MONO, "middle")
    # aujourd'hui
    if 130 <= tx <= W - 40:
        c.add(f'<line x1="{tx:.0f}" y1="48" x2="{tx:.0f}" y2="{h - 14}" stroke="{th["fg"]}" stroke-opacity=".45" stroke-dasharray="2 3"/>')
        c.t(tx, 42, "aujourd'hui", th["dim"], 10.5, anchor="middle")
    return c.svg("Objectifs 2027 sous forme de graphe git. Branche vigie : les étapes du projet Vigie, fusionnées fin février. "
                 "Branche certifications : 4 certifications en janvier. Branche main : candidatures en Master en mars, stage du 28 juin au 28 août, "
                 "Master en alternance en septembre 2027. Cap : ingénieur DevOps, cloud et cybersécurité.")

# ================================================================ grille GitHub + prénom
FONT = {  # police 5x7 (3 de large pour le I)
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["111", "010", "010", "010", "010", "010", "111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
}
JOURS = {1: "lun.", 3: "mer.", 5: "ven."}


def contributions_grid(th, days, exact, today, word="SOUHAIL"):
    h = 196
    c = Canvas(th, h)
    c.tile(0, 0, W, h, "CONTRIBUTIONS")
    total = sum(n for d, n in days if today - timedelta(days=365) < d <= today)
    if exact:
        c.t(W - 18, 27, f'{total} contributions sur 12 mois', th["dim"], 13, anchor="end")
    weeks = 53
    # la grille commence un dimanche, comme sur GitHub
    start = today - timedelta(days=(today.weekday() + 1) % 7 + 7 * (weeks - 1))
    grid = dict(days)
    vals = sorted(n for d, n in days if d >= start and n > 0)
    q = [vals[int(len(vals) * f)] for f in (.25, .5, .75)] if vals else [1, 2, 3]
    def level(n):
        if not exact:
            return n
        if n <= 0:
            return 0
        return 1 if n <= q[0] else 2 if n <= q[1] else 3 if n <= q[2] else 4
    scale = th.get("scale", ["#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364"])
    s, g = 12, 3
    gx, gy = 118, 56
    # cases du prénom
    lit = {}
    col = (weeks - (sum(len(FONT[ch][0]) for ch in word) + len(word) - 1)) // 2
    for li, ch in enumerate(word):
        for r, row in enumerate(FONT[ch]):
            for k, bit in enumerate(row):
                if bit == "1":
                    lit[(col + k, r)] = li
        col += len(FONT[ch][0]) + 1
    DUR = 12.0
    # mois
    last_m = None
    for i in range(weeks):
        d = start + timedelta(days=7 * i)
        if d.month != last_m and d.day <= 7 and i < weeks - 2:
            c.t(gx + i * (s + g), gy - 10, MOIS[d.month - 1], th["dim"], 11)
        last_m = d.month
    for r, lab in JOURS.items():
        c.t(gx - 10, gy + r * (s + g) + 10.5, lab, th["dim"], 10.5, anchor="end")
    for i in range(weeks):
        for j in range(7):
            d = start + timedelta(days=7 * i + j)
            if d > today:
                continue
            base = scale[level(grid.get(d, 0))]
            x, y = gx + i * (s + g), gy + j * (s + g)
            if (i, j) in lit:
                on = 1.2 + lit[(i, j)] * .32
                kt = f"0;{on / DUR:.3f};{(on + .25) / DUR:.3f};{7.4 / DUR:.3f};{8.4 / DUR:.3f};1"
                vals_ = f"{base};{base};#56d364;#56d364;{base};{base}"
            else:
                kt = f"0;{1.0 / DUR:.3f};{1.6 / DUR:.3f};{7.4 / DUR:.3f};{8.4 / DUR:.3f};1"
                vals_ = f"{base};{base};{scale[0]};{scale[0]};{base};{base}"
            c.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" rx="2.5" fill="{base}">'
                  f'<animate attributeName="fill" values="{vals_}" keyTimes="{kt}" dur="{DUR}s" repeatCount="indefinite"/></rect>')
    # légende
    ly = gy + 7 * (s + g) + 12
    c.t(gx, ly + 10, "Mise à jour automatique toutes les heures", th["mut"], 11)
    lx = W - 18 - 5 * (s + g) - 38
    c.t(lx - 6, ly + 10, "Moins", th["dim"], 11, anchor="end")
    for k in range(5):
        c.add(f'<rect x="{lx + k * (s + g):.1f}" y="{ly}" width="{s}" height="{s}" rx="2.5" fill="{scale[k]}"/>')
    c.t(lx + 5 * (s + g) + 2, ly + 10, "Plus", th["dim"], 11)
    return c.svg(f"Calendrier de contributions GitHub de Souhail Hassini : {total} contributions sur 12 mois. "
                 f"Le prénom {word.capitalize()} s'y dessine par animation.")


# ================================================================ projets
def check(c, x, y, ok, delay):
    th = c.th
    if ok:
        c.add(f'<g class="rise" style="animation-delay:{delay:.2f}s"><circle cx="{x}" cy="{y}" r="8" fill="#238636" fill-opacity=".25"/>'
              f'<path d="M{x - 3.6},{y + .2} l2.4,2.4 l4.8,-5" stroke="#3fb950" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')
    else:
        c.add(f'<line x1="{x - 4}" y1="{y}" x2="{x + 4}" y2="{y}" stroke="{th["mut"]}" stroke-width="1.6" stroke-linecap="round"/>')


def project_tile(c, X, PW, h, title, lines, stats, role, chips, info, today):
    th = c.th
    c.tile(X, 0, PW, h)
    c.t(X + 18, 32, title, th["fg"], 16, "600")
    c.t(X + PW - 18, 32, "voir le dépôt ↗", "#4493f8", 12, "500", anchor="end")
    for k, ln in enumerate(lines):
        c.t(X + 18, 56 + k * 18, ln, th["dim"], 13)
    # chiffres clés
    sw = (PW - 36) / len(stats)
    for k, (val, lab) in enumerate(stats):
        x = X + 18 + k * sw
        if k:
            c.add(f'<line x1="{x - 10:.1f}" y1="100" x2="{x - 10:.1f}" y2="136" stroke="{th["edge"]}"/>')
        c.t(x, 118, val, th["fg"], 22, "700", cls="fade", delay=.3 + k * .12)
        c.t(x, 135, lab, th["dim"], 11.5)
    c.t(X + 18, 162, f'<tspan fill="{th["dim"]}">Mon rôle :</tspan> {role}', th["fg"], 13, "500")
    x = X + 18
    for nm in chips:
        x += c.chip(x, 186, nm) + 6
    c.add(f'<line x1="{X + 18}" y1="{h - 33}" x2="{X + PW - 18}" y2="{h - 33}" stroke="{th["edge"]}"/>')
    if info:
        c.add(f'<circle cx="{X + 22}" cy="{h - 16}" r="3.5" fill="{th["acc"]}" class="pulse"/>')
        c.t(X + 32, h - 12, f'Dernière mise à jour {since(info["last"], today)} '
            f'<tspan fill="{th["dim"]}">· {info["total"]} commits</tspan>', "#c9d1d9", 12)
    else:
        c.t(X + 18, h - 12, "Historique des commits sur le dépôt", th["dim"], 12)


def projet_svg(th, key, pdata, today):
    h, PW = 236, 493
    c = Canvas(th, h)
    if key == "rugby":
        project_tile(c, 0, PW, h, "Coupe du monde féminine de rugby",
                     ["Base de données relationnelle des 10 éditions (1991–2025) :", "modélisation, requêtes, vues, procédures et triggers."],
                     [("10", "éditions"), ("17 149", "lignes de données"), ("8", "tables en BCNF"), ("3", "SGBD")],
                     "chef de projet et responsable des tests", ["PostgreSQL", "MySQL", "Oracle", "SQL"], pdata.get("rugby"), today)
        aria = ("Coupe du monde féminine de rugby : base de données de 10 éditions, 17 149 lignes, 8 tables en BCNF, 3 SGBD ; "
                "chef de projet et responsable des tests.")
    else:
        project_tile(c, 0, PW, h, "Moteur de calcul parallèle et distribué",
                     ["Rendu réparti sur threads, processus et machines en réseau,", "avec tolérance aux pannes. Projet en binôme."],
                     [("110 s", "au lieu de 7 min 30"), ("×4", "plus rapide"), ("12", "cœurs en parallèle")],
                     "conception et développement en C", ["C", "POSIX", "Sockets TCP", "Make"], pdata.get("moteur"), today)
        aria = "Moteur de calcul distribué en C : 110 secondes au lieu de 7 min 30, 4 fois plus rapide sur 12 cœurs."
    return c.svg(aria).replace(f'viewBox="0 0 {W} {h}" width="{W}"', f'viewBox="0 0 {PW} {h}" width="{PW}"')


# ================================================================ formation (schéma FR / EN)
TXT = {
    "fr": dict(title="Formation", path="Parcours, projets et compétences",
               projects=[("Calendrier puzzle", "C"), ("Irregular Verbs", "Android"), ("Présidents des USA", "PHP · SQL"),
                         ("Coupe du monde rugby", "SQL"), ("Moteur distribué", "C · TCP")], skills="Compétences", certs="Certifications · janvier 2027", root="Mon cap", root2="DevOps, cloud et cyber", st={"prévue": "prévue", "obtenue": "obtenue"},
               steps=[("Licence 1", "algorithmique · Python", "validée"), ("Licence 2", "Java · C · bases de données", "validée"),
                      ("Licence 3", "génie logiciel · systèmes · réseaux", "en cours"), ("Master", "DevOps · cloud · cyber", "sept. 2027")],
               boxes=[("Conception logicielle", "POO · UML · SOLID · tests JUnit"), ("Bases de données", "modélisation · BCNF · SQL avancé"),
                      ("Systèmes", "threads · processus · sockets TCP"), ("Algorithmique", "arbres · complexité · backtracking")]),
    "en": dict(title="Education", path="Path, projects and skills",
               projects=[("Calendar puzzle", "C"), ("Irregular Verbs", "Android"), ("US Presidents", "PHP · SQL"),
                         ("Rugby World Cup DB", "SQL"), ("Distributed engine", "C · TCP")], skills="Skills", certs="Certifications · January 2027", root="My goal", root2="DevOps, cloud & security", st={"prévue": "planned", "obtenue": "earned"},
               steps=[("Year 1", "algorithms · Python", "completed"), ("Year 2", "Java · C · databases", "completed"),
                      ("Year 3", "software eng. · systems · networks", "in progress"), ("Master's", "DevOps · cloud · security", "Sept. 2027")],
               boxes=[("Software design", "OOP · UML · SOLID · JUnit tests"), ("Databases", "modelling · BCNF · advanced SQL"),
                      ("Systems", "threads · processes · TCP sockets"), ("Algorithms", "trees · complexity · backtracking")]),
}
# ---- certifications : passer le statut à "obtenue" quand c'est fait
CERTS = [  # (domaine, nom, organisme, statut)
    ("cloud", "Applied Skills Azure", "Microsoft", "prévue"),
    ("cyber", "Certified Fundamentals", "Fortinet", "prévue"),
    ("ia", "AI Fluency", "Anthropic", "prévue"),
    ("ia", "Claude API", "Anthropic", "prévue"),
]
DOMAINS = {"fr": {"cloud": "Cloud", "cyber": "Cybersécurité", "ia": "Intelligence artificielle"},
           "en": {"cloud": "Cloud", "cyber": "Cybersecurity", "ia": "Artificial intelligence"}}


def status_icon(c, x, y, st, k=0):
    """Icônes de statut façon GitHub Actions : fait, en cours, à venir."""
    if st == "fait":
        c.add(f'<circle cx="{x}" cy="{y}" r="8" fill="#238636"/><path d="M{x - 3.6},{y + .2} l2.4,2.4 l4.8,-5" stroke="#fff" stroke-width="1.7" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    elif st == "en cours":
        c.add(f'<circle cx="{x}" cy="{y}" r="7" fill="none" stroke="#d29922" stroke-opacity=".3" stroke-width="2"/>'
              f'<path d="M{x},{y - 7} a7,7 0 0 1 7,7" fill="none" stroke="#d29922" stroke-width="2" stroke-linecap="round">'
              f'<animateTransform attributeName="transform" type="rotate" from="0 {x} {y}" to="360 {x} {y}" dur="1s" repeatCount="indefinite"/></path>')
    elif st == "outil":
        c.add(f'<circle cx="{x}" cy="{y}" r="8" fill="#1f6feb" fill-opacity=".18"/><circle cx="{x}" cy="{y}" r="3" fill="#4493f8"/>')
    else:
        c.add(f'<circle cx="{x}" cy="{y}" r="7" fill="none" stroke="#6e7681" stroke-width="1.6"/>')


def workflow(c, y0, cols, edges, headers, delay0=0.0):
    """Graphe façon GitHub Actions. cols = [[(titre, sous-titre, statut), ...], ...] ; edges = [((col, i), (col, j)), ...]."""
    th = c.th
    n = len(cols)
    cw, gap = 262, (W - 36 - 3 * 262) / 2 if n == 3 else 80
    xs = [18 + k * (cw + gap) for k in range(n)]
    rowh, ch = 46, 36
    tallest = max(len(col) for col in cols)
    pos = {}
    for ci, col in enumerate(cols):
        off = (tallest - len(col)) * rowh / 2
        for ri, _ in enumerate(col):
            pos[(ci, ri)] = (xs[ci], y0 + off + ri * rowh)
    for ci, hd in enumerate(headers):
        c.t(xs[ci] + 2, y0 - 12, hd, th["mut"], 11, "500")
    # connecteurs
    for k, (a_, b_) in enumerate(edges):
        (x1, y1), (x2, y2) = pos[a_], pos[b_]
        x1 += cw
        y1 += ch / 2
        y2 += ch / 2
        mx = (x1 + x2) / 2
        d = f"M{x1:.0f},{y1:.0f} C{mx:.0f},{y1:.0f} {mx:.0f},{y2:.0f} {x2:.0f},{y2:.0f}"
        src_st = cols[a_[0]][a_[1]][2]
        dst_st = cols[b_[0]][b_[1]][2]
        running = dst_st == "en cours" or (src_st == "en cours" and dst_st == "à venir")
        c.add(f'<path d="{d}" fill="none" stroke="#484f58" stroke-width="1.6"'
              + (' stroke-dasharray="5 4"><animate attributeName="stroke-dashoffset" values="18;0" dur="1s" repeatCount="indefinite"/></path>' if running else '/>'))
        c.add(f'<circle cx="{x1:.0f}" cy="{y1:.0f}" r="3" fill="{th["tile"]}" stroke="#6e7681" stroke-width="1.4"/>'
              f'<circle cx="{x2:.0f}" cy="{y2:.0f}" r="3" fill="{th["tile"]}" stroke="#6e7681" stroke-width="1.4"/>')
    # cartes
    k = 0
    for ci, col in enumerate(cols):
        for ri, (title, sub, st) in enumerate(col):
            x, y = pos[(ci, ri)]
            c.add(f'<g class="rise" style="animation-delay:{delay0 + k * .06:.2f}s"><rect x="{x + .5}" y="{y + .5}" width="{cw - 1}" height="{ch - 1}" rx="6" '
                  f'fill="#151b23" stroke="{th["edge"]}"/></g>')
            status_icon(c, x + 18, y + ch / 2, st, k)
            c.t(x + 34, y + ch / 2 + 4.5, f'{title} <tspan fill="{th["dim"]}" font-weight="400" font-size="11.5">{sub}</tspan>',
                th["fg"], 12.5, "600")
            k += 1
    return y0 + tallest * rowh


def formation(th, lang="fr"):
    T = TXT[lang]
    h = 586
    c = Canvas(th, h)
    c.tile(0, 0, W, h)
    c.t(18, 30, T["path"], th["fg"], 14, "600")
    st_year = ["fait", "fait", "en cours", "à venir"]
    years = [(name, st, s_) for (name, kw, st), s_ in zip(T["steps"], st_year)]
    years = [(n_, "· " + lab, s_) for n_, lab, s_ in years]
    projs = [(name, "· " + tech, "fait") for name, tech in T["projects"]]
    order = [3, 0, 1, 2]  # algorithmique, conception, bases de données, systèmes
    skills = [(T["boxes"][i][0], "", "outil") for i in order]
    edges = [((0, 0), (0, 1)), ((0, 1), (1, 0)), ((0, 1), (1, 1)), ((0, 2), (1, 3)), ((0, 2), (1, 4)),
             ((1, 0), (2, 0)), ((1, 1), (2, 1)), ((1, 2), (2, 2)), ((1, 3), (2, 2)), ((1, 4), (2, 3))]
    hd = {"fr": ["Années", "Projets", "Compétences"], "en": ["Years", "Projects", "Skills"]}[lang]
    # la progression des années se lit dans la 1re colonne : liens verticaux L1 → L2 → L3 → Master
    cols = [years, projs, skills]
    yend = workflow(c, 70, cols, [e for e in edges if e[0][0] != e[1][0]], hd)
    # liens verticaux entre années
    x = 18 + 18
    for r in range(3):
        y1 = 70 + (5 - 4) * 46 / 2 + r * 46 + 36
        c.add(f'<line x1="{x}" y1="{y1:.0f}" x2="{x}" y2="{y1 + 10:.0f}" stroke="#484f58" stroke-width="1.6"/>')
    # certifications
    c.add(f'<line x1="18" y1="{yend + 14:.0f}" x2="{W - 18}" y2="{yend + 14:.0f}" stroke="{th["edge"]}"/>')
    c.t(18, yend + 44, T["certs"], th["fg"], 14, "600")
    doms = []
    for d_, *_ in CERTS:
        if d_ not in doms:
            doms.append(d_)
    root = [(T["root"], "· " + T["root2"], "en cours")]
    dcol = [(DOMAINS[lang][d_], "", "outil") for d_ in doms]
    ccol = [(name, "· " + org, "fait" if st == "obtenue" else "à venir") for d_, name, org, st in CERTS]
    cedges = [((0, 0), (1, k)) for k in range(len(doms))] + [((1, doms.index(d_)), (2, k)) for k, (d_, *_) in enumerate(CERTS)]
    hd2 = {"fr": ["Objectif", "Domaines", "Certifications"], "en": ["Goal", "Domains", "Certifications"]}[lang]
    workflow(c, yend + 84, [root, dcol, ccol], cedges, hd2, .5)
    aria = {"fr": "Graphe de mon parcours : Licence 1 et 2 validées, Licence 3 en cours, Master en septembre 2027 ; projets reliés à leur année "
                  "et aux compétences développées. Certifications prévues en janvier 2027 : Azure, Fortinet, AI Fluency, Claude API.",
            "en": "Graph of my path: years 1 and 2 completed, year 3 in progress, Master's from September 2027; projects linked to their year "
                  "and to the skills they built. Planned certifications in January 2027: Azure, Fortinet, AI Fluency, Claude API."}[lang]
    return c.svg(aria)


# ================================================================ problèmes → solutions
def solutions(th):
    h = 190
    c = Canvas(th, h)
    c.tile(0, 0, W, h)
    c.t(18, 30, "Un problème, une solution", th["fg"], 14, "600")
    c.t(W - 18, 30, f'Toujours en apprentissage : <tspan fill="{th["fg"]}">Docker · Azure · CI/CD</tspan>', th["dim"], 12.5, anchor="end")
    cols = [(18, "Problème"), (392, "Ce que j'ai fait"), (766, "Résultat")]
    for x, lab in cols:
        c.t(x, 58, lab, th["mut"], 11.5, "500")
    rows = [("Un rendu vidéo bien trop lent", "Calcul réparti sur threads, processus et machines", "7 min 30 → 110 s"),
            ("Une machine tombe en panne en plein calcul", "Détection par délai d'attente, nettoyage propre", "Calcul qui tient bon"),
            ("Trois SGBD aux syntaxes différentes", "Scripts adaptés à PostgreSQL, MySQL et Oracle", "Une base, trois déploiements"),
            ("Un profil GitHub figé et vite dépassé", "Script Python planifié avec GitHub Actions", "Cette page, toujours à jour")]
    for k, (pb, so, re_) in enumerate(rows):
        y = 86 + k * 29
        c.add(f'<line x1="18" y1="{y - 19}" x2="{W - 18}" y2="{y - 20}" stroke="{th["edge"]}" stroke-opacity=".7"/>')
        g = f'<g class="fade" style="animation-delay:{.2 + k * .25:.2f}s">'
        c.add(g)
        c.t(18, y, pb, "#c9d1d9", 13)
        c.add(f'<path d="M352,{y - 4} h22 m-5,-4 l5,4 l-5,4" stroke="{th["mut"]}" stroke-width="1.4" fill="none"/>')
        c.t(392, y, so, th["fg"], 13, "500")
        c.add(f'<path d="M726,{y - 4} h22 m-5,-4 l5,4 l-5,4" stroke="{th["mut"]}" stroke-width="1.4" fill="none"/>')
        c.add(f'<circle cx="772" cy="{y - 4}" r="3.5" fill="{th["acc"]}"/>')
        c.t(784, y, re_, "#3fb950", 13, "600")
        c.add("</g>")
    return c.svg("Un problème, une solution. Rendu trop lent : calcul réparti, de 7 min 30 à 110 s. Panne d'une machine : détection et nettoyage, "
                 "le calcul tient bon. Trois SGBD : scripts adaptés, une base et trois déploiements. Profil figé : script Python et GitHub Actions, "
                 "page toujours à jour. Toujours en apprentissage : Docker, Azure, CI/CD.")


# ================================================================ résumé en anglais
def summary_en(th):
    h = 230
    c = Canvas(th, h)
    c.tile(0, 0, W, h)
    c.t(18, 34, "Souhail Hassini", th["fg"], 20, "600", cls="rise")
    c.t(196, 34, "Computer Science undergraduate · France · heading towards DevOps, cloud and security", th["dim"], 13)
    cols = [
        ("Looking for", [("Internship", "June 28 – August 28, 2027"), ("Work-study Master's", "from September 2027"),
                         ("Location", "anywhere in France · French and English fluent")]),
        ("Projects", [("Rugby World Cup database", "17,149 rows · BCNF · 3 DBMS"), ("Distributed computing engine", "7 min 30 → 110 s, fault tolerant"),
                      ("Vigie, in progress", "monitoring · Docker · CI/CD · Azure")]),
        ("How I work", [("Curious", "I learn by building real projects"), ("Problem solver", "from a slow render to a 4× speed-up"),
                        ("Team player", "project lead, in charge of testing")]),
    ]
    cw = (W - 36 - 2 * 14) / 3
    for k, (head, items) in enumerate(cols):
        x = 18 + k * (cw + 14)
        c.add(f'<g class="rise" style="animation-delay:{.15 + k * .12:.2f}s"><rect x="{x + .5:.1f}" y="56.5" width="{cw - 1:.1f}" height="156" rx="6" fill="#151b23" stroke="{th["edge"]}"/></g>')
        c.t(x + 16, 82, head, th["fg"], 13.5, "600")
        for r, (a_, b_) in enumerate(items):
            y = 112 + r * 40
            c.add(f'<circle cx="{x + 20:.1f}" cy="{y - 4}" r="3" fill="{th["acc"]}"/>')
            c.t(x + 32, y, a_, th["fg"], 12.5, "600")
            c.t(x + 32, y + 16, b_, th["dim"], 11.5)
    return c.svg("Souhail Hassini, Computer Science undergraduate in France heading towards DevOps, cloud and security. Looking for an internship "
                 "from June 28 to August 28, 2027 and a work-study Master's from September 2027, anywhere in France. Projects: Rugby World Cup "
                 "database, distributed computing engine, Vigie in progress. Curious, problem solver, team player.")


# ================================================================ boutons de contact
ICONS = {  # icônes simples 16x16, style Octicons
    "download": '<path d="M8 2v8m0 0-3.2-3.2M8 10l3.2-3.2M3 13h10" stroke="{c}" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
    "link": '<path d="M6.6 9.4a2.6 2.6 0 0 0 3.7 0l2.2-2.2a2.6 2.6 0 0 0-3.7-3.7l-.9.9M9.4 6.6a2.6 2.6 0 0 0-3.7 0L3.5 8.8a2.6 2.6 0 0 0 3.7 3.7l.9-.9" stroke="{c}" stroke-width="1.5" fill="none" stroke-linecap="round"/>',
    "mail": '<rect x="2" y="3.5" width="12" height="9" rx="1.6" stroke="{c}" stroke-width="1.5" fill="none"/><path d="m2.6 4.4 5.4 4.2 5.4-4.2" stroke="{c}" stroke-width="1.5" fill="none" stroke-linejoin="round"/>',
}


def button(label, icon, primary=False, sub=""):
    """Carte de contact : pastille colorée, deux lignes de texte, flèche."""
    w, h = 250, 56
    col = {"link": "#0a66c2", "mail": "#2ea043", "download": "#2ea043"}[icon]
    if icon == "link":  # monogramme « in »
        ic = (f'<rect x="14" y="12" width="32" height="32" rx="7" fill="{col}"/>'
              f'<text x="30" y="34" font-family="{SANS}" font-size="16" font-weight="700" fill="#fff" text-anchor="middle">in</text>')
    else:
        ic = (f'<rect x="14" y="12" width="32" height="32" rx="7" fill="{col}" fill-opacity=".18" stroke="{col}" stroke-opacity=".5"/>'
              f'<g transform="translate(22 20)">{ICONS[icon].replace("{c}", "#3fb950")}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label} {sub}">'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="8" fill="#151b23" stroke="#30363d"/>{ic}'
            f'<text x="60" y="25" font-family="{SANS}" font-size="14" font-weight="600" fill="#e6edf3">{label}</text>'
            f'<text x="60" y="42" font-family="{SANS}" font-size="12" fill="#9198a1">{sub}</text>'
            f'<path d="M{w - 30},{h / 2 + 5} l8,-8 m-6,0 h6 v6" stroke="#9198a1" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')


# ================================================================ main
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="docs")
    ap.add_argument("--theme", default=os.environ.get("PROFILE_THEME", THEME), choices=list(THEMES))
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--today")
    a = ap.parse_args()
    now = datetime.now(PARIS) if PARIS else datetime.now()
    today = date.fromisoformat(a.today) if a.today else now.date()
    if a.demo:
        (days, weather), exact = demo(today), True
        pdata = demo_projects(today)
    else:
        tok = os.environ.get("GITHUB_TOKEN")
        (days, exact), weather, pdata = fetch_days(tok), None, fetch_projects(tok)
    th = THEMES[a.theme]
    os.makedirs(a.outdir, exist_ok=True)
    for name, content in [("hero.svg", hero(th)), ("contributions.svg", contributions_grid(th, days, exact, today)),
                          ("projet_rugby.svg", projet_svg(th, "rugby", pdata, today)),
                          ("projet_moteur.svg", projet_svg(th, "moteur", pdata, today)),
                          ("ligne2.svg", ligne2(th, weather, pdata, today)), ("feuille_de_route.svg", roadmap(th, today, pdata)),
                          # ("btn_cv.svg", button("Télécharger mon CV", "download", True)),  # à réactiver avec le CV
                          ("solutions.svg", solutions(th)),
                          ("formation.svg", formation(th, "fr")), ("summary_en.svg", summary_en(th)), ("formation_en.svg", formation(th, "en")),
                          ("btn_linkedin.svg", button("LinkedIn", "link", sub="Souhail Hassini")), ("btn_email.svg", button("E-mail", "mail", sub="Me contacter directement"))]:
        with open(os.path.join(a.outdir, name), "w", encoding="utf-8") as f:
            f.write(content)
    print(f"thème {a.theme} : fichiers écrits dans {a.outdir}")

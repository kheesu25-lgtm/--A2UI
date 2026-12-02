"""PC 부품 샘플 데이터 생성 (가격/스펙은 데모용 근사값. 실제 데이터로 교체하세요)."""
import json, pathlib

P = []
def add(cat, id_, name, price, spec, tags, note, **compat):
    P.append(dict(id=id_, category=cat, name=name, price_krw=price, spec=spec, tags=tags, note=note, **compat))

# CPU: socket, tdp(W), igpu
add("cpu","r5-7600","AMD 라이젠5 7600",260000,"6코어 12스레드 · AM5 · 내장그래픽",["사무","가성비","게임"],"입문~중급 만능. 내장그래픽 있어 사무용은 그래픽카드 없이 가능.",socket="AM5",tdp=65,igpu=True)
add("cpu","r7-7700","AMD 라이젠7 7700",380000,"8코어 16스레드 · AM5 · 내장그래픽",["영상편집","코딩","게임"],"멀티코어 작업과 게임 균형형.",socket="AM5",tdp=65,igpu=True)
add("cpu","r7-7800x3d","AMD 라이젠7 7800X3D",520000,"8코어 · 3D V-Cache · AM5",["게임"],"게이밍 최강급. 내장그래픽 없음, 그래픽카드 필수.",socket="AM5",tdp=120,igpu=False)
add("cpu","r5-5600","AMD 라이젠5 5600",150000,"6코어 12스레드 · AM4",["가성비","게임","사무"],"저예산 게이밍 가성비. DDR4 사용. 내장그래픽 없음.",socket="AM4",tdp=65,igpu=False)
add("cpu","i5-14400f","인텔 i5-14400F",290000,"10코어 · LGA1700",["가성비","게임"],"가성비 게이밍. 내장그래픽 없음.",socket="LGA1700",tdp=65,igpu=False)
add("cpu","i5-13400","인텔 i5-13400",270000,"10코어 · LGA1700 · 내장그래픽",["사무","가성비","코딩"],"사무·코딩용 가성비. 내장그래픽 있음.",socket="LGA1700",tdp=65,igpu=True)
add("cpu","i7-14700k","인텔 i7-14700K",560000,"20코어 · LGA1700 · 내장그래픽",["영상편집","3D","코딩"],"멀티코어 최상급. 발열·전력 큼, 좋은 파워 필요.",socket="LGA1700",tdp=125,igpu=True)

# 메인보드: socket, mem_type, form
add("mb","b650m","B650M 보드 (mATX, DDR5)",160000,"AM5 · DDR5 · mATX",["가성비"],"AM5 입문용 mATX 보드.",socket="AM5",mem_type="DDR5",form="mATX")
add("mb","b650-atx","B650 보드 (ATX, DDR5)",210000,"AM5 · DDR5 · ATX",["영상편집","게임"],"확장성 좋은 ATX 보드.",socket="AM5",mem_type="DDR5",form="ATX")
add("mb","b650i","B650I 보드 (ITX, DDR5)",260000,"AM5 · DDR5 · Mini-ITX",["소형"],"작은 PC용 ITX 보드.",socket="AM5",mem_type="DDR5",form="ITX")
add("mb","b550m","B550M 보드 (mATX, DDR4)",110000,"AM4 · DDR4 · mATX",["가성비"],"AM4 가성비 보드.",socket="AM4",mem_type="DDR4",form="mATX")
add("mb","b760m-d5","B760M 보드 (mATX, DDR5)",170000,"LGA1700 · DDR5 · mATX",["가성비"],"인텔 12~14세대용 DDR5 mATX.",socket="LGA1700",mem_type="DDR5",form="mATX")
add("mb","b760m-d4","B760M 보드 (mATX, DDR4)",140000,"LGA1700 · DDR4 · mATX",["가성비"],"인텔 12~14세대용 DDR4 mATX. 램 비용 절약.",socket="LGA1700",mem_type="DDR4",form="mATX")
add("mb","z790","Z790 보드 (ATX, DDR5)",330000,"LGA1700 · DDR5 · ATX",["영상편집","3D"],"오버클럭용 고급 ATX 보드.",socket="LGA1700",mem_type="DDR5",form="ATX")

# RAM: type, gb
add("ram","ddr5-16","DDR5 16GB (8x2)",70000,"DDR5-5600 16GB",["사무","가성비"],"사무·인강용 최소 구성.",type="DDR5",gb=16)
add("ram","ddr5-32","DDR5 32GB (16x2)",120000,"DDR5-5600 32GB",["게임","영상편집","코딩"],"게임·편집 권장 용량.",type="DDR5",gb=32)
add("ram","ddr5-64","DDR5 64GB (32x2)",230000,"DDR5-5600 64GB",["영상편집","3D"],"무거운 편집·3D용.",type="DDR5",gb=64)
add("ram","ddr4-16","DDR4 16GB (8x2)",50000,"DDR4-3200 16GB",["사무","가성비"],"DDR4 입문 구성.",type="DDR4",gb=16)
add("ram","ddr4-32","DDR4 32GB (16x2)",90000,"DDR4-3200 32GB",["게임","코딩"],"DDR4 권장 구성.",type="DDR4",gb=32)

# GPU: tdp, length_mm
add("gpu","rtx3050","RTX 3050 6GB",300000,"6GB · 전력 130W · 길이 230mm",["가성비","사무"],"입문용. 가벼운 게임과 편집.",tdp=130,length_mm=230)
add("gpu","rx7600","라데온 RX 7600 8GB",330000,"8GB · 전력 165W · 길이 205mm",["가성비","게임"],"FHD 게이밍 가성비. 짧아서 작은 케이스에 유리.",tdp=165,length_mm=205)
add("gpu","rtx4060","RTX 4060 8GB",400000,"8GB · 전력 115W · 길이 240mm",["게임","가성비","영상편집"],"FHD 게이밍 저전력 인기 모델.",tdp=115,length_mm=240)
add("gpu","rtx4060ti","RTX 4060 Ti 8GB",560000,"8GB · 전력 160W · 길이 250mm",["게임","영상편집"],"QHD 게이밍 입문.",tdp=160,length_mm=250)
add("gpu","rx7800xt","라데온 RX 7800 XT 16GB",700000,"16GB · 전력 263W · 길이 267mm",["게임"],"QHD 고성능, 16GB 대용량.",tdp=263,length_mm=267)
add("gpu","rtx4070s","RTX 4070 SUPER 12GB",880000,"12GB · 전력 220W · 길이 300mm",["게임","영상편집","3D"],"QHD/4K 겸용 고성능. NVENC 인코딩 강점.",tdp=220,length_mm=300)
add("gpu","rtx4080s","RTX 4080 SUPER 16GB",1550000,"16GB · 전력 320W · 길이 340mm",["3D","영상편집","게임"],"최상급 크리에이터/4K 게이밍. 큰 케이스와 큰 파워 필요.",tdp=320,length_mm=340)

# SSD
add("ssd","nvme-500","NVMe SSD 500GB",70000,"PCIe 4.0 · 500GB",["가성비","사무"],"OS와 기본 프로그램용.")
add("ssd","nvme-1t","NVMe SSD 1TB",110000,"PCIe 4.0 · 1TB",["게임","코딩"],"권장 용량.")
add("ssd","nvme-2t","NVMe SSD 2TB",200000,"PCIe 4.0 · 2TB",["영상편집","3D"],"대용량 작업용.")
add("ssd","sata-1t","SATA SSD 1TB",90000,"SATA · 1TB",["가성비"],"속도는 느리지만 저렴.")

# PSU: watts
add("psu","psu-450","파워 450W (80+ Bronze)",60000,"450W",["사무","가성비"],"내장그래픽 사무용 PC에 적합.",watts=450)
add("psu","psu-550","파워 550W (80+ Bronze)",70000,"550W",["가성비"],"보급형 그래픽카드까지 가능.",watts=550)
add("psu","psu-650","파워 650W (80+ Gold)",90000,"650W",["게임"],"중급 그래픽카드 권장.",watts=650)
add("psu","psu-750","파워 750W (80+ Gold)",120000,"750W",["게임","영상편집"],"고급 구성 권장.",watts=750)
add("psu","psu-850","파워 850W (80+ Gold)",160000,"850W",["영상편집","3D"],"최상급 그래픽카드까지.",watts=850)
add("psu","psu-1000","파워 1000W (80+ Platinum)",230000,"1000W",["3D"],"최고급/업그레이드 여유.",watts=1000)

# 케이스: forms(지원 보드), max_gpu_mm
add("case","case-matx","mATX 미니타워 케이스",60000,"mATX/ITX · 그래픽카드 최대 300mm",["가성비"],"가성비 케이스.",forms=["mATX","ITX"],max_gpu_mm=300)
add("case","case-compact","컴팩트 mATX 케이스",55000,"mATX/ITX · 그래픽카드 최대 250mm",["가성비","소형"],"작은 책상용. 큰 그래픽카드는 안 들어감.",forms=["mATX","ITX"],max_gpu_mm=250)
add("case","case-atx","ATX 미들타워 케이스",90000,"ATX/mATX/ITX · 그래픽카드 최대 360mm",["게임","영상편집"],"쿨링과 확장성 좋음.",forms=["ATX","mATX","ITX"],max_gpu_mm=360)
add("case","case-itx","ITX 소형 케이스",140000,"ITX · 그래픽카드 최대 245mm",["소형"],"초소형 PC용.",forms=["ITX"],max_gpu_mm=245)

p = pathlib.Path(__file__).parent / "parts.json"
p.write_text(json.dumps(P, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", len(P), "parts")

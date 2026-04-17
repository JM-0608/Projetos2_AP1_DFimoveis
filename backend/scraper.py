import re
import time
import logging
from typing import List, Dict, Any

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

logger = logging.getLogger(__name__)

def _criar_driver(headless: bool = False) -> uc.Chrome:
    """Cria o Chrome com opções anti-bot reforçadas, sem conflitos."""
    options = uc.ChromeOptions()
    
    # Opções padrão de estabilidade
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    
    # Desativa a flag de automação (o undetected já faz parte disso, mas essa ajuda)
    options.add_argument("--disable-blink-features=AutomationControlled")
    
    # Finge ser um navegador Chrome normal de um usuário comum (User-Agent)
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

    if headless:
        options.add_argument("--headless=new")
        
    # Retorna o driver (sem os experimental_options conflituosos)
    return uc.Chrome(options=options)

def _limpar_preco(texto: str) -> float | None:
    if not texto: return None
    nums = re.sub(r"[^\d,]", "", texto).replace(",", ".")
    try: return float(nums)
    except (ValueError, TypeError): return None

def _limpar_numero(texto: str) -> int | None:
    if not texto: return None
    m = re.search(r"\d+", texto)
    return int(m.group()) if m else None

def _limpar_m2(texto: str) -> float | None:
    if not texto: return None
    m = re.search(r"[\d,\.]+", texto)
    if not m: return None
    try: return float(m.group().replace(",", "."))
    except ValueError: return None

def _selecionar_combo(driver, campo_id: str, valor: str):
    """Interage com os combos select2 do DFImóveis com tolerância menor."""
    if not valor:
        return
    
    print(f"👉 Preenchendo filtro '{campo_id}' com o valor '{valor}'...")
    wait_curto = WebDriverWait(driver, 5) 

    for tentativa in range(2): 
        try:
            campo = wait_curto.until(EC.presence_of_element_located((By.ID, campo_id)))
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
            time.sleep(0.5)
            
            try: campo.click()
            except Exception: driver.execute_script("arguments[0].click();", campo)

            busca = wait_curto.until(EC.visibility_of_element_located((By.CLASS_NAME, "select2-search__field")))
            busca.send_keys(Keys.CONTROL, "a")
            busca.send_keys(Keys.BACKSPACE)
            busca.send_keys(valor)
            time.sleep(1)

            opcoes = driver.find_elements(By.XPATH, f"//li[contains(@class,'select2-results__option') and normalize-space()='{valor}']")
            if opcoes:
                try: opcoes[0].click()
                except Exception: driver.execute_script("arguments[0].click();", opcoes[0])
            else:
                busca.send_keys(Keys.ENTER)
            
            print(f"✅ Filtro '{valor}' aplicado com sucesso!")
            return

        except Exception as e:
            print(f"⚠️ Tentativa {tentativa + 1} falhou no campo '{campo_id}'.")
            time.sleep(1)
            
    print(f"❌ ERRO CRÍTICO: Não foi possível preencher o campo '{campo_id}'!")

def raspar_imoveis(
    tipo_operacao: str = "ALUGUEL",
    tipo_imovel: str = "APARTAMENTO",
    estado: str = "DF",
    cidade: str = "PLANO PILOTO",
    bairro: str = "",
    headless: bool = False, # <-- Mudamos o padrão para False aqui também
) -> List[Dict[str, Any]]:
    
    print("🤖 INICIANDO O SCRAPER!")
    url = "https://www.dfimoveis.com.br/"
    dados: List[Dict[str, Any]] = []
    
    print(f"🌐 Abrindo navegador... (Headless = {headless})")
    driver = _criar_driver(headless=headless)
    wait = WebDriverWait(driver, 10)

    try:
        print("🔗 Acessando dfimoveis.com.br...")
        driver.get(url)

        try:
            print("🍪 Limpando sessão antiga...")
            driver.delete_all_cookies()
            driver.execute_script("window.localStorage.clear();")
            driver.execute_script("window.sessionStorage.clear();")
            driver.get(url)
            time.sleep(2)
        except Exception:
            pass

        try:
            print("⚖️ Tentando aceitar LGPD...")
            botao = WebDriverWait(driver, 3).until(EC.element_to_be_clickable((By.ID, "btn-lgpd")))
            botao.click()
        except Exception:
            print("ℹ️ Botão LGPD não encontrado ou já aceito.")

        filtros = [
            ("select2-negocios-container", tipo_operacao),
            ("select2-tipos-container", tipo_imovel),
            ("select2-estados-container", estado),
            ("select2-cidades-container", cidade),
        ]
        if bairro:
            filtros.append(("select2-bairros-container", bairro))

        for campo_id, valor in filtros:
            _selecionar_combo(driver, campo_id, valor) 
            time.sleep(1.5)

        print("🔍 Clicando no botão de busca...")
        try:
            botao_busca = wait.until(EC.element_to_be_clickable((By.ID, "botaoDeBusca")))
            botao_busca.click()
        except Exception as e:
            print("❌ ERRO: Botão de busca não encontrado! O layout do site mudou ou o CAPTCHA bloqueou?")
            raise e

        pagina = 1
        while True:
            wait.until(EC.presence_of_element_located((By.ID, "resultadoDaBuscaDeImoveis")))
            cards = driver.find_elements(By.XPATH, "//div[@id='resultadoDaBuscaDeImoveis']//a[contains(@href, '/imovel/')]")
            print(f"📄 Raspando Página {pagina}: {len(cards)} anúncios encontrados.")

            for card in cards:
                dado: Dict[str, Any] = {"tipo_operacao": tipo_operacao, "tipo_imovel": tipo_imovel, "cidade": cidade}

                try: dado["endereco"] = card.find_element(By.CLASS_NAME, "ellipse-text").text.strip()
                except Exception: dado["endereco"] = ""

                try:
                    subtitulo = card.find_element(By.CLASS_NAME, "imovel-title").text
                    partes = subtitulo.split(",")
                    dado["bairro"] = partes[-2].strip() if len(partes) >= 2 else bairro
                except Exception: dado["bairro"] = bairro

                try: dado["preco_texto"] = card.find_element(By.CLASS_NAME, "body-large").text.strip()
                except Exception: dado["preco_texto"] = ""

                try: dado["quartos_texto"] = card.find_element(By.XPATH, ".//div[contains(text(),'Quarto') and contains(@class,'rounded-pill')]").text
                except Exception: dado["quartos_texto"] = ""

                try: dado["suites_texto"] = card.find_element(By.XPATH, ".//div[contains(text(),'Su') and contains(@class,'rounded-pill')]").text
                except Exception: dado["suites_texto"] = ""

                try: dado["metragem_texto"] = card.find_element(By.XPATH, ".//div[contains(@class,'web-view') and contains(text(),'m²')]").text
                except Exception: dado["metragem_texto"] = ""

                try: dado["vagas_texto"] = card.find_element(By.XPATH, ".//div[contains(@class,'rounded-pill') and (contains(text(),'Vaga') or contains(text(),'Vagas'))]").text
                except Exception: dado["vagas_texto"] = ""

                try: dado["imobiliaria"] = card.find_element(By.CLASS_NAME, "imovel-imobiliaria").text.strip()
                except Exception: dado["imobiliaria"] = ""

                try: dado["link"] = card.get_attribute("href") or ""
                except Exception: dado["link"] = ""

                dados.append(dado)

            try:
                proximo = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "span.btn.next")))
                if "disabled" in (proximo.get_attribute("class") or ""): break
                driver.execute_script("arguments[0].click();", proximo)
                pagina += 1
                time.sleep(2)
            except Exception:
                break

    except Exception as e:
        print(f"🛑 OCORREU UM ERRO FATAL DURANTE O SCRAPING: {e}")
    finally:
        print("🧹 Fechando o navegador...")
        driver.quit()

    return dados

def tratar_dados(dados_brutos: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    tratados = []
    for d in dados_brutos:
        tratados.append({
            "tipo_operacao": d.get("tipo_operacao", "ALUGUEL"),
            "tipo_imovel": d.get("tipo_imovel", "APARTAMENTO"),
            "endereco": d.get("endereco") or None,
            "bairro": d.get("bairro") or None,
            "cidade": d.get("cidade") or None,
            "preco": _limpar_preco(d.get("preco_texto", "")),
            "quartos": _limpar_numero(d.get("quartos_texto", "")),
            "suites": _limpar_numero(d.get("suites_texto", "")),
            "tamanho_m2": _limpar_m2(d.get("metragem_texto", "")),
            "vagas": _limpar_numero(d.get("vagas_texto", "")),
            "imobiliaria": d.get("imobiliaria") or None,
            "link": d.get("link") or None,
        })
    return tratados
#!/usr/bin/env python3
"""
Google Click Bot - Versão com ChromeDriver automático
"""

import time
import json
import csv
import os
import re
import random
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
import requests

class GoogleClickBot:
    def __init__(self, headless=False):
        print("🤖 Inicializando bot...")
        
        # Configurar Chrome
        options = Options()
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Diretório de download
        self.download_dir = os.path.abspath("downloads")
        os.makedirs(self.download_dir, exist_ok=True)
        
        # Configurar download automático
        prefs = {
            "download.default_directory": self.download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        options.add_experimental_option("prefs", prefs)
        
        if headless:
            options.add_argument('--headless')
        
        # Download automático do ChromeDriver correto
        print("📥 Baixando ChromeDriver compatível...")
        service = Service(ChromeDriverManager().install())
        
        # Iniciar driver
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Resultados
        self.emails_encontrados = set()
        self.arquivos_processados = []
        self.resultados_json = []
        
        # Regex para emails
        self.email_regex = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
        
        print("✅ Bot pronto!")
    
    def digitar_no_google(self, dork):
        """Digita o dork no Google e pesquisa"""
        print(f"\n🔍 Pesquisando: {dork}")
        
        try:
            self.driver.get("https://www.google.com")
            time.sleep(random.uniform(2, 4))
            
            # Encontrar caixa de pesquisa
            search_box = self.driver.find_element(By.NAME, "q")
            search_box.clear()
            
            # Digitar como humano (com delays)
            for char in dork:
                search_box.send_keys(char)
                time.sleep(random.uniform(0.1, 0.3))
            
            time.sleep(random.uniform(1, 2))
            search_box.send_keys(Keys.RETURN)
            
            # Aguardar resultados
            time.sleep(random.uniform(3, 5))
            print("✅ Resultados carregados")
            
        except Exception as e:
            print(f"❌ Erro na pesquisa: {e}")
    
    def clicar_no_link(self, url, index):
        """Clica em um link específico e muda para nova aba"""
        print(f"  🖱️  Clicando no link {index+1}")
        
        try:
            # Encontrar todos os links de resultados
            links = self.driver.find_elements(By.CSS_SELECTOR, "a")
            
            for link in links:
                href = link.get_attribute("href")
                if href and url in href:
                    # Abrir em nova aba (Ctrl+Click)
                    link.send_keys(Keys.CONTROL + Keys.RETURN)
                    time.sleep(random.uniform(3, 5))
                    
                    # Mudar para nova aba
                    self.driver.switch_to.window(self.driver.window_handles[-1])
                    return True
            
            return False
            
        except Exception as e:
            print(f"  ❌ Erro ao clicar: {e}")
            return False
    
    def baixar_arquivos_da_pagina(self):
        """Baixa todos os arquivos .txt e .pdf da página atual"""
        print("  📥 Procurando arquivos para baixar...")
        
        arquivos_baixados = []
        
        try:
            # Encontrar todos os links
            links = self.driver.find_elements(By.TAG_NAME, "a")
            
            for link in links:
                try:
                    href = link.get_attribute("href")
                    texto = link.text.lower()
                    
                    if href:
                        # Procurar por arquivos .txt ou .pdf
                        if href.endswith(('.txt', '.pdf')) or '.txt' in texto or '.pdf' in texto:
                            print(f"    📄 Arquivo encontrado: {href.split('/')[-1]}")
                            
                            # Baixar o arquivo
                            try:
                                response = requests.get(href, timeout=30)
                                if response.status_code == 200:
                                    nome_arquivo = href.split('/')[-1]
                                    if not nome_arquivo or '.' not in nome_arquivo:
                                        nome_arquivo = f"arquivo_{int(time.time())}.txt"
                                    
                                    caminho = os.path.join(self.download_dir, nome_arquivo)
                                    
                                    with open(caminho, 'wb') as f:
                                        f.write(response.content)
                                    
                                    arquivos_baixados.append({
                                        'url': href,
                                        'caminho': caminho,
                                        'nome': nome_arquivo
                                    })
                                    print(f"      ✅ Baixado: {nome_arquivo}")
                                    
                                    # Extrair emails
                                    emails = self.extrair_emails_do_arquivo(caminho)
                                    if emails:
                                        self.emails_encontrados.update(emails)
                                        print(f"      ✉️  Encontrados {len(emails)} emails")
                                        
                                        # Adicionar aos resultados
                                        self.resultados_json.append({
                                            'arquivo': nome_arquivo,
                                            'url': href,
                                            'emails': list(emails),
                                            'timestamp': datetime.now().isoformat()
                                        })
                                    
                                    time.sleep(random.uniform(1, 2))
                                    
                            except Exception as e:
                                print(f"      ❌ Erro ao baixar: {e}")
                                
                except Exception as e:
                    continue
            
        except Exception as e:
            print(f"  ❌ Erro ao procurar arquivos: {e}")
        
        return arquivos_baixados
    
    def extrair_emails_do_arquivo(self, caminho):
        """Extrai emails de um arquivo"""
        emails = set()
        
        try:
            # Tentar diferentes encodings
            for encoding in ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']:
                try:
                    with open(caminho, 'r', encoding=encoding) as f:
                        conteudo = f.read()
                        emails = set(self.email_regex.findall(conteudo))
                        if emails:
                            break
                except:
                    continue
                    
        except Exception as e:
            print(f"    ⚠️  Erro ao ler arquivo: {e}")
        
        return emails
    
    def voltar_para_google(self):
        """Fecha a aba atual e volta para o Google"""
        print("  ↩️  Voltando para o Google")
        
        try:
            # Fechar aba atual
            self.driver.close()
            
            # Voltar para primeira aba
            self.driver.switch_to.window(self.driver.window_handles[0])
            time.sleep(random.uniform(2, 3))
            
        except Exception as e:
            print(f"  ❌ Erro ao voltar: {e}")
    
    def rolar_pagina(self):
        """Rola a página como um humano"""
        try:
            # Rolar para baixo
            self.driver.execute_script(f"window.scrollBy(0, {random.randint(300, 700)});")
            time.sleep(random.uniform(1, 2))
            
            # Rolar para cima um pouco
            self.driver.execute_script(f"window.scrollBy(0, -{random.randint(50, 150)});")
            time.sleep(random.uniform(0.5, 1))
            
        except Exception as e:
            print(f"  ⚠️  Erro ao rolar: {e}")
    
    def processar_dork(self, dork, max_links=10):
        """Processa um dork: clica em links, baixa arquivos, extrai emails"""
        
        # 1. Digitar no Google
        self.digitar_no_google(dork)
        
        # 2. Encontrar links de resultados
        print("\n📋 Encontrando links nos resultados...")
        
        try:
            # Esperar resultados carregarem
            time.sleep(random.uniform(3, 5))
            
            # Encontrar todos os links de resultados
            links = self.driver.find_elements(By.CSS_SELECTOR, "a")
            urls_interessantes = []
            
            for link in links:
                try:
                    href = link.get_attribute("href")
                    if href and 'http' in href and not any(x in href for x in ['google.com', 'youtube.com']):
                        urls_interessantes.append(href)
                except:
                    continue
            
            # Remover duplicatas e limitar
            urls_interessantes = list(set(urls_interessantes))[:max_links]
            print(f"✅ Encontrados {len(urls_interessantes)} links interessantes")
            
        except Exception as e:
            print(f"❌ Erro ao encontrar links: {e}")
            return
        
        # 3. Processar cada link
        for i, url in enumerate(urls_interessantes):
            print(f"\n  📍 [{i+1}/{len(urls_interessantes)}] Acessando: {url[:80]}...")
            
            # Clicar no link
            if self.clicar_no_link(url, i):
                
                # Rolar a página
                self.rolar_pagina()
                
                # Baixar arquivos
                arquivos = self.baixar_arquivos_da_pagina()
                
                # Voltar para o Google
                self.voltar_para_google()
                
                # Delay entre links
                time.sleep(random.uniform(3, 6))
            
            # Delay aleatório entre links
            time.sleep(random.uniform(2, 4))
        
        print(f"\n📊 Total de emails até agora: {len(self.emails_encontrados)}")
    
    def salvar_resultados(self, nome_base="coleta"):
        """Salva todos os resultados"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Criar pasta de resultados
        os.makedirs("resultados", exist_ok=True)
        
        # JSON completo
        with open(f"resultados/{nome_base}_{timestamp}.json", 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': timestamp,
                'total_emails': len(self.emails_encontrados),
                'emails': sorted(list(self.emails_encontrados)),
                'detalhes': self.resultados_json
            }, f, indent=2, ensure_ascii=False)
        
        # CSV simples
        with open(f"resultados/{nome_base}_{timestamp}.csv", 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['email'])
            for email in sorted(self.emails_encontrados):
                writer.writerow([email])
        
        # TXT puro
        with open(f"resultados/{nome_base}_{timestamp}.txt", 'w', encoding='utf-8') as f:
            for email in sorted(self.emails_encontrados):
                f.write(email + '\n')
        
        print("\n" + "="*60)
        print(f"✅ RESULTADOS SALVOS:")
        print(f"📁 resultados/{nome_base}_{timestamp}.json")
        print(f"📁 resultados/{nome_base}_{timestamp}.csv")
        print(f"📁 resultados/{nome_base}_{timestamp}.txt")
        print(f"📊 Total de emails: {len(self.emails_encontrados)}")
        print("="*60)
    
    def fechar(self):
        """Fecha o navegador"""
        print("\n🛑 Fechando navegador...")
        self.driver.quit()

def main():
    print("="*70)
    print("GOOGLE CLICK BOT - Simula humano clicando em resultados")
    print("="*70)
    
    # Lista de dorks para testar
    dorks = [
        'intitle:"index of" emails.txt',
        'intitle:"index of" contacts.txt',
        'intitle:"index of" clientes.txt',
        'filetype:pdf "email" site:.com.br',
        'filetype:txt "contato" site:.com.br',
    ]
    
    print("\n📋 DORKS DISPONÍVEIS:")
    for i, dork in enumerate(dorks, 1):
        print(f"{i}. {dork}")
    
    print("\nOpções:")
    print("1. Executar um dork específico")
    print("2. Executar todos os dorks")
    print("3. Digitar dork personalizado")
    
    opcao = input("\n👉 Escolha: ").strip()
    
    # Inicializar bot
    bot = GoogleClickBot(headless=False)  # False para ver o navegador
    
    try:
        if opcao == '1':
            try:
                idx = int(input("Número do dork: ")) - 1
                if 0 <= idx < len(dorks):
                    max_links = int(input("Quantos links visitar (recomendo 5-10): ") or "10")
                    bot.processar_dork(dorks[idx], max_links)
                else:
                    print("Dork inválido")
            except ValueError:
                print("Opção inválida")
        
        elif opcao == '2':
            max_links = int(input("Quantos links por dork (recomendo 3-5): ") or "5")
            for dork in dorks:
                bot.processar_dork(dork, max_links)
                if dork != dorks[-1]:
                    print("\n⏸️  Aguardando 15 segundos antes do próximo dork...")
                    time.sleep(15)
        
        elif opcao == '3':
            dork = input("Digite seu dork: ").strip()
            if dork:
                max_links = int(input("Quantos links visitar: ") or "10")
                bot.processar_dork(dork, max_links)
        
        # Salvar resultados
        if bot.emails_encontrados:
            bot.salvar_resultados()
        else:
            print("\n❌ Nenhum email encontrado")
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrompido pelo usuário")
    
    finally:
        # Salvar resultados parciais se houver
        if bot.emails_encontrados:
            bot.salvar_resultados("coleta_parcial")
        
        # Fechar navegador
        bot.fechar()

if __name__ == "__main__":
    main()
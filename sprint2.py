import datetime
import json
import random
import time

# --- CONFIGURAÇÕES DO SISTEMA ---
POTENCIA_MAXIMA_ESTACAO = 50.0  # Limite de potência total da estação em kW
PRECO_BASE_KWH = 1.50  # Preço base por kWh em R$


class SessaoRecarga:
    def __init__(self, id_sessao, id_veiculo, capacidade_bateria):
        self.id_sessao = id_sessao
        self.id_veiculo = id_veiculo
        self.capacidade_bateria = capacidade_bateria  # em kWh
        self.soc_atual = random.randint(10, 40)  # Estado de Carga inicial (%)
        self.potencia_alocada = 0.0  # kW atuais alocados
        self.energia_consumida = 0.0  # kWh consumidos na sessão
        self.inicio = datetime.datetime.now()
        self.status = "Carregando"

    def calcular_tarifa_atual(self):
        """ Lógica de Tarifação Dinâmica (Critério 3) """
        hora_atual = datetime.datetime.now().hour
        # Horário de pico: 18h às 21h (Tarifa mais cara)
        if 18 <= hora_atual <= 21:
            fator_horario = 1.4
        # Horário de vento/madrugada: 00h às 06h (Tarifa mais barata)
        elif 0 <= hora_atual <= 6:
            fator_horario = 0.8
        else:
            fator_horario = 1.0

        return PRECO_BASE_KWH * fator_horario

    def atualizar_progresso(self):
        """ Simula a passagem do tempo e consumo de energia """
        if self.status != "Carregando":
            return

        # Simula o consumo de 1 minuto de carga concentrado em um ciclo
        # Energia (kWh) = Potência (kW) * Tempo (h) -> 1 min = 1/60h
        energia_injetada = self.potencia_alocada * (1 / 60)
        self.energia_consumida += energia_injetada

        # Atualiza o SOC (State of Charge)
        incremento_soc = (energia_injetada / self.capacidade_bateria) * 100
        self.soc_atual = min(100.0, self.soc_atual + incremento_soc)

        if self.soc_atual >= 100.0:
            self.status = "Concluído"
            self.potencia_alocada = 0.0


class GerenciadorRecarga:
    def __init__(self):
        self.sessoes = {}
        self.contador_sessoes = 1

    def simular_envio_ocpp(self, tipo_mensagem, dados):
        """ Simulação consistente de mensagens OCPP via JSON (Critério 4) """
        mensagem_ocpp = {
            "ocpp_version": "2.0.1",
            "message_id": random.randint(100000, 999999),
            "timestamp": datetime.datetime.now().isoformat(),
            "action": tipo_mensagem,
            "payload": dados
        }
        print(f"\n[OCPP >> TRANSMISSÃO]: {json.dumps(mensagem_ocpp, indent=2)}")
        # Simula o recebimento do servidor (Acknowledgment)
        print(f"[OCPP << CONFIRMAÇÃO]: Mensagem {mensagem_ocpp['message_id']} processada com sucesso pelo backend.")

    def adicionar_veiculo(self, id_veiculo, capacidade_bateria):
        """ Cria e gerencia múltiplas sessões (Critério 1) """
        id_s = f"SES-{self.contador_sessoes:03d}"
        nova_sessao = SessaoRecarga(id_s, id_veiculo, capacidade_bateria)
        self.sessoes[id_s] = nova_sessao
        self.contador_sessoes += 1

        print(f"\n[SISTEMA] Veículo {id_veiculo} conectado com sucesso na sessão {id_s}!")

        # Notifica o sistema externo via protocolo simulado
        self.simular_envio_ocpp("AuthorizeRequest", {"idToken": id_veiculo})
        self.simular_envio_ocpp("TransactionEventStarted", {"transactionId": id_s, "soc": nova_sessao.soc_atual})

        self.balancear_potencia()

    def balancear_potencia(self):
        """ Controle Inteligente de Demanda / Smart Charging (Critério 2) """
        sessoes_ativas = [s for s in self.sessoes.values() if s.status == "Carregando"]
        num_ativas = len(sessoes_ativas)

        if num_ativas == 0:
            return

        print(f"\n[SMART CHARGING] Balanceando carga para {num_ativas} veículo(s) ativo(s)...")
        print(f"Capacidade Total da Estação: {POTENCIA_MAXIMA_ESTACAO} kW")

        # Demanda teórica se cada veículo pedisse o máximo padrão de um carregador AC (ex: 22 kW)
        potencia_nominal_por_veiculo = 22.0
        demanda_total_teorica = num_ativas * potencia_nominal_por_veiculo

        if demanda_total_teorica <= POTENCIA_MAXIMA_ESTACAO:
            # Há potência de sobra para todos operarem no máximo
            for sessao in sessoes_ativas:
                sessao.potencia_alocada = potencia_nominal_por_veiculo
        else:
            # Limite atingido! Divide a potência igualmente/proporcionalmente entre as sessões ativas
            potencia_reduzida = POTENCIA_MAXIMA_ESTACAO / num_ativas
            for sessao in sessoes_ativas:
                sessao.potencia_alocada = potencia_reduzida
            print(
                f">>> ALERTA: Limite da estação atingido! Potência limitada a {potencia_reduzida:.2f} kW por veículo.")

    def atualizar_sistema(self):
        """ Atualiza o estado de todas as sessões e envia telemetria """
        for sessao in list(self.sessoes.values()):
            if sessao.status == "Carregando":
                sessao.atualizar_progresso()
                # Envia atualização periódica no padrão OCPP (MeterValues)
                self.simular_envio_ocpp("MeterValuesRequest", {
                    "transactionId": sessao.id_sessao,
                    "soc": round(sessao.soc_atual, 1),
                    "energyDelivered": round(sessao.energia_consumida, 2),
                    "powerAllocated": round(sessao.potencia_alocada, 2)
                })
        self.balancear_potencia()

    def encerrar_sessao(self, id_sessao):
        if id_sessao in self.sessoes:
            sessao = self.sessoes[id_sessao]
            if sessao.status == "Carregando":
                sessao.status = "Encerrada pelo Usuário"
                sessao.potencia_alocada = 0.0

            custo_total = sessao.energia_consumida * sessao.calcular_tarifa_atual()
            print(f"\n[SISTEMA] Sessão {id_sessao} finalizada.")

            # Envia evento de encerramento externo
            self.simular_envio_ocpp("TransactionEventEnded", {
                "transactionId": id_sessao,
                "totalEnergy": round(sessao.energia_consumida, 2),
                "totalCost": round(custo_total, 2)
            })
            self.balancear_potencia()
        else:
            print("\n[ERRO] Sessão não encontrada.")

    def gerar_relatorio(self):
        """ Exibe o relatório detalhado de todas as sessões em tela """
        print("\n" + "=" * 70)
        print("          RELATÓRIO DE GERENCIAMENTO DE RECARGA (SPRINT 2)          ")
        print("=" * 70)
        if not self.sessoes:
            print("Nenhuma sessão registrada até o momento.")
            return

        print(f"{'ID':<10}{'Veículo':<12}{'Status':<15}{'SOC (%)':<10}{'Potência (kW)':<15}{'Consumo (kWh)'}")

        for s in self.sessoes.values():
            print(
                f"{s.id_sessao:<10}{s.id_veiculo:<12}{s.status:<15}{round(s.soc_atual, 1):<10}{round(s.potencia_alocada, 1):<15}{round(s.energia_consumida, 2)}")



# --- INTERATIVIDADE: MENU PRINCIPAL (Critério 6) ---
def menu():
    gerenciador = GerenciadorRecarga()

    # Inicia com 3 veículos fictícios para demonstração rápida (atende Critério 1)
    gerenciador.adicionar_veiculo("ABC-1234", 40.0)
    gerenciador.adicionar_veiculo("XYZ-5678", 60.0)
    gerenciador.adicionar_veiculo("EVO-9999", 75.0)

    while True:
        print("\n MENU: SISTEMA INTELIGENTE DE RECARGA ")
        print("1. Conectar Novo Veículo (Múltiplas Sessões)")
        print("2. Avançar Tempo / Simular Progresso (Ver OCPP & Smart Charging)")
        print("3. Encerrar uma Sessão de Recarga")
        print("4. Exibir Relatório de Carga Atual")
        print("5. Sair do Sistema")

        opcao = input("Escolha uma opção (1-5): ")

        if opcao == "1":
            placa = input("Digite a placa do veículo: ").upper()
            try:
                bateria = float(input("Capacidade da bateria em kWh (ex: 50): "))
                gerenciador.adicionar_veiculo(placa, bateria)
            except ValueError:
                print("[ERRO] Entrada inválida de capacidade.")

        elif opcao == "2":
            print("\n[SIMULAÇÃO] Passando o tempo (1 ciclo de carga)...")
            gerenciador.atualizar_sistema()

        elif opcao == "3":
            id_s = input("Digite o ID da sessão para encerrar (ex: SES-001): ").upper()
            gerenciador.encerrar_sessao(id_s)

        elif opcao == "4":
            gerenciador.gerar_relatorio()

        elif opcao == "5":
            print("\nEncerrando o Sistema de Gerenciamento. Até logo!")
            break
        else:
            print("\n[ERRO] Opção inválida. Tente novamente.")


if __name__ == "__main__":
    menu()
 
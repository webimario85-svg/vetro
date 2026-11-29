using System.Collections.Generic;
namespace Launcher.Ui {
 internal static class PtBr {
  private static readonly Dictionary<string,string> Words = new Dictionary<string,string> {
   { "All apps", "Todos os apps" },
   { "Samsung Home", "Inicio Samsung" },
   { "Sources", "Entradas" },
   { "Settings", "Configurações" },
   { "App store", "Loja de apps" },
   { "Control center", "Central de controle" },
   { "Task manager", "Gerenciador de tarefas" },
   { "Audio output", "Saída de som" },
   { "Picture mode", "Modo de imagem" },
   { "Sleep timer", "Timer de desligamento" },
   { "TV speakers", "Alto-falantes da TV" },
   { "Turn off screen", "Desligar tela" },
   { "Dynamic", "Dinâmico" },
   { "Entertain", "Entretenimento" },
   { "Standard", "Padrão" },
   { "Movie", "Filme" },
   { "Calibrated Night", "Calibrado noite" },
   { "Calibrated Day", "Calibrado dia" },
   { "Adaptive Picture", "Imagem adaptável" },
   { "Filmmaker Mode", "Modo Filmmaker" },
   { "Game", "Jogo" },
   { "See colours", "Ver cores" },
   { "Another mode", "Outro modo" },
   { "Not available", "Indisponível" },
   { "Off", "Desligado" },
   { "Reading the sound outputs.", "Consultando saídas de som." },
   { "Back", "Voltar" },
   { "Move", "Mover" },
   { "Remove", "Remover" },
   { "Add", "Adicionar" },
   { "Cancel", "Cancelar" },
   { "Choose", "Escolher" },
   { "No apps running", "Nenhum app em execução" },
  };
  internal static string Text(string value) { string result; return value != null && Words.TryGetValue(value, out result) ? result : value; }
 }
}

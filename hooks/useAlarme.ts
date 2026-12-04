import { useCallback, useEffect, useMemo, useRef } from 'react';
import { setAudioModeAsync, useAudioPlayer } from 'expo-audio';

/**
 * Alarme de fim de bloco: o som que a pessoa ouve quando os minutos acabam.
 *
 * Três decisões explicadas:
 *
 * 1. **Repete até alguém reagir** (`player.loop`). Um bipe único se perde
 *    se a pessoa saiu da mesa para pegar água — o alarme de um despertador
 *    toca até ser desligado, e aqui vale a mesma regra.
 * 2. **Toca mesmo com o celular no silencioso** (`playsInSilentMode`).
 *    Silencioso é o estado mais comum de quem está focado; um alarme que
 *    respeita o silencioso não cumpre o papel de alarme.
 * 3. **Um som por vez** (`soandoRef`). O `onComplete` do timer já garante
 *    um disparo por ciclo, mas fechar e reabrir a folha de conclusão não
 *    pode empilhar outro toque por cima do que está soando.
 */
export function useAlarme() {
  // `require` (e não `import`) porque só o Metro entende `.wav` como som:
  // um `import` comum faria o TypeScript procurar um módulo que não existe.
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const player = useAudioPlayer(require('../assets/alarme.wav'));
  const soandoRef = useRef(false);

  useEffect(() => {
    // `duckOthers`: se a pessoa está com música ligada, a música abaixa e o
    // alarme aparece — sem derrubar o que ela escolheu ouvir.
    void setAudioModeAsync({ playsInSilentMode: true, interruptionMode: 'duckOthers' }).catch(error =>
      console.error('Erro ao preparar modo de áudio:', error),
    );
  }, []);

  const tocar = useCallback(() => {
    if (soandoRef.current) return;
    soandoRef.current = true;
    try {
      player.loop = true;
      // Voltar ao início: um segundo toque no mesmo ciclo precisa do bipe
      // inteiro, não da metade que sobrou da vez anterior.
      void player.seekTo(0);
      player.play();
    } catch (error) {
      // Áudio é acessório: o aviso na tela já apareceu, falhar o som não
      // pode derrubar a tela do timer.
      soandoRef.current = false;
      console.error('Erro ao tocar alarme:', error);
    }
  }, [player]);

  const parar = useCallback(() => {
    if (!soandoRef.current) return;
    soandoRef.current = false;
    try {
      player.loop = false;
      player.pause();
    } catch (error) {
      console.error('Erro ao parar alarme:', error);
    }
  }, [player]);

  // Sair da tela com o alarme tocando deixaria o som solto no ar.
  useEffect(
    () => () => {
      try {
        player.pause();
      } catch {
        // Player já liberado pelo desmonte: não há o que pausar.
      }
    },
    [player],
  );

  // Objeto estável: sem o `useMemo`, cada render devolvia um `{ tocar, parar }`
  // novo e os callbacks da tela eram recriados sem motivo.
  return useMemo(() => ({ tocar, parar }), [tocar, parar]);
}
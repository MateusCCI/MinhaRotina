import { useNavigation } from '@react-navigation/native';

/**
 * Os navegadores do app não declaram ParamList — são montados por condição
 * (Auth X Main) e as telas novas entram de vez nesse barco. Este hook dá um
 * nome para a forma que a gente realmente usa, em vez de casts soltos pelo
 * código. Se um dia o projeto tipar as ParamLists, some este arquivo.
 */
export function useSimpleNavigation(): {
  navigate: (screen: string) => void;
  goBack: () => void;
} {
  return useNavigation() as unknown as {
    navigate: (screen: string) => void;
    goBack: () => void;
  };
}

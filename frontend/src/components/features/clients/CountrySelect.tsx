import { useState } from "react";
import { X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface CountrySelectProps {
  clientId: number;
  selectedCountries: string[];
  onCountriesChange: (countries: string[]) => void;
}

const COUNTRY_LIST: { code: string; name: string }[] = [
  { code: "BR", name: "Brasil" },
  { code: "US", name: "EUA" },
  { code: "PT", name: "Portugal" },
  { code: "AR", name: "Argentina" },
  { code: "CL", name: "Chile" },
  { code: "CO", name: "Colombia" },
  { code: "MX", name: "Mexico" },
  { code: "UY", name: "Uruguai" },
  { code: "PY", name: "Paraguai" },
  { code: "DE", name: "Alemanha" },
  { code: "FR", name: "Franca" },
  { code: "GB", name: "Reino Unido" },
  { code: "ES", name: "Espanha" },
  { code: "IT", name: "Italia" },
  { code: "NL", name: "Holanda" },
  { code: "JP", name: "Japao" },
  { code: "CN", name: "China" },
  { code: "IN", name: "India" },
  { code: "CA", name: "Canada" },
  { code: "AU", name: "Australia" },
];

function getCountryName(code: string): string {
  return COUNTRY_LIST.find((c) => c.code === code)?.name ?? code;
}

export function CountrySelect({
  selectedCountries,
  onCountriesChange,
}: CountrySelectProps) {
  const [selectKey, setSelectKey] = useState(0);
  const availableCountries = COUNTRY_LIST.filter(
    (c) => !selectedCountries.includes(c.code),
  );

  function handleAdd(code: string) {
    if (!selectedCountries.includes(code)) {
      onCountriesChange([...selectedCountries, code]);
    }
    // Reset select to placeholder
    setSelectKey((k) => k + 1);
  }

  function handleRemove(code: string) {
    onCountriesChange(selectedCountries.filter((c) => c !== code));
  }

  return (
    <div className="border-t border-[#334155] pt-6">
      <h3 className="text-[20px] font-semibold leading-tight text-[#e2e8f0]">
        Paises Esperados
      </h3>
      <p className="mt-1 text-sm text-[#94a3b8]">
        Acessos de fora dos paises configurados gerarao alerta de geolocalizacao suspeita.
      </p>

      <div className="mt-4 flex flex-col gap-3">
        {/* Selected countries as badge pills */}
        {selectedCountries.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {selectedCountries.map((code) => (
              <Badge
                key={code}
                variant="secondary"
                className="flex items-center gap-1 transition-transform duration-150"
              >
                {getCountryName(code)}
                <button
                  type="button"
                  onClick={() => handleRemove(code)}
                  className="ml-1 rounded-full p-0.5 hover:bg-[#334155]"
                  aria-label={`Remover ${getCountryName(code)}`}
                >
                  <X className="size-3" />
                </button>
              </Badge>
            ))}
          </div>
        ) : (
          <p className="text-sm text-[#94a3b8]">
            Nenhum pais configurado. Deteccao de geolocalizacao suspeita desativada.
          </p>
        )}

        {/* Country dropdown */}
        {availableCountries.length > 0 && (
          <Select key={selectKey} onValueChange={handleAdd}>
            <SelectTrigger className="w-full max-w-xs">
              <SelectValue placeholder="Adicionar pais..." />
            </SelectTrigger>
            <SelectContent>
              {availableCountries.map((country) => (
                <SelectItem key={country.code} value={country.code}>
                  {country.name} ({country.code})
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        )}
      </div>
    </div>
  );
}

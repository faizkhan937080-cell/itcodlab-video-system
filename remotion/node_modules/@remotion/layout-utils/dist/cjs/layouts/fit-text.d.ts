import type { ModifyableCSSProperties, TextTransform } from '../layouts/measure-text';
export declare const fitText: ({ text, withinWidth, fontFamily, fontVariantNumeric, fontWeight, letterSpacing, validateFontIsLoaded, additionalStyles, textTransform, }: {
    text: string;
    withinWidth: number;
    fontFamily: string;
    fontWeight?: number | string;
    letterSpacing?: string;
    fontVariantNumeric?: string;
    validateFontIsLoaded?: boolean;
    textTransform?: TextTransform;
    additionalStyles?: ModifyableCSSProperties;
}) => {
    fontSize: number;
};

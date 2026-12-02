import { useEffect, useRef, useState } from 'react';

interface ElementSize {
    width: number;
    height: number;
}

/** Tracks an element's content box. Zero until the first browser measurement. */
export const useElementSize = <Element extends HTMLElement>() => {
    const ref = useRef<Element>(null);
    const [size, setSize] = useState<ElementSize>({ width: 0, height: 0 });

    useEffect(() => {
        const element = ref.current;

        if (!element) {
            return;
        }

        const observer = new ResizeObserver(([entry]) => {
            if (entry) {
                setSize({
                    width: entry.contentRect.width,
                    height: entry.contentRect.height,
                });
            }
        });

        observer.observe(element);

        return () => {
            observer.disconnect();
        };
    }, []);

    return [ref, size] as const;
};

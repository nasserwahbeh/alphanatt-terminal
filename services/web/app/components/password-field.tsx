import { Eye, EyeOff } from 'lucide-react';
import type { ComponentProps } from 'react';
import { useState } from 'react';
import { Button } from './button';
import { TextField } from './text-field';

type PasswordFieldProps = Omit<ComponentProps<typeof TextField>, 'type' | 'className'>;

/** Password input with a control to reveal what was typed. */
export const PasswordField = (props: PasswordFieldProps) => {
    const [isRevealed, setIsRevealed] = useState(false);
    const Icon = isRevealed ? EyeOff : Eye;

    return (
        <div className="relative">
            <TextField
                type={isRevealed ? 'text' : 'password'}
                autoCapitalize="none"
                spellCheck={false}
                className="pe-12"
                {...props}
            />
            <Button
                variant="ghost"
                size="icon"
                aria-label={isRevealed ? 'Hide password' : 'Show password'}
                className="absolute end-1 top-7 pointer-coarse:size-8"
                onClick={() => {
                    setIsRevealed(!isRevealed);
                }}
            >
                <Icon aria-hidden />
            </Button>
        </div>
    );
};

import { useState } from 'react'

interface VirtualKeyboardProps {
  onKeyPress: (key: string) => void
  onBackspace: () => void
  onClear?: () => void
  onEnter?: () => void
  onClose?: () => void
}

export default function VirtualKeyboard({ onKeyPress, onBackspace, onClear, onEnter, onClose }: VirtualKeyboardProps) {
  const [isShift, setIsShift] = useState(false)
  const [isCapsLock, setIsCapsLock] = useState(false)
  const [isNumbers, setIsNumbers] = useState(false)

  const handleKeyClick = (key: string) => {
    if (isShift && !isNumbers && !isCapsLock) {
      onKeyPress(key.toUpperCase())
      setIsShift(false) // Shift off after one key (unless caps lock)
    } else if (isCapsLock && !isNumbers && key.match(/[a-z]/)) {
      onKeyPress(key.toUpperCase())
    } else {
      onKeyPress(key)
    }
  }

  const handleShiftClick = () => {
    setIsShift(!isShift)
    // Caps lock takes precedence
    if (isCapsLock) {
      setIsCapsLock(false)
    }
  }

  const handleCapsLockClick = () => {
    setIsCapsLock(!isCapsLock)
    setIsShift(false) // Shift off when caps lock is toggled
  }

  const handleNumbersToggle = () => {
    setIsNumbers(!isNumbers)
    setIsShift(false)
  }

  const handleBackspace = () => {
    onBackspace()
  }

  const handleClear = () => {
    if (onClear) {
      onClear()
    }
  }

  const handleEnter = () => {
    if (onEnter) {
      onEnter()
    }
  }

  const qwertyLayout = [
    ['q', 'w', 'e', 'r', 't', 'y', 'u', 'i', 'o', 'p'],
    ['a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l'],
    ['z', 'x', 'c', 'v', 'b', 'n', 'm']
  ]

  const numbersLayout = [
    ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
    ['-', '/', ':', ';', '(', ')', '$', '&', '@', '"'],
    ['.', ',', '?', '!', "'", '[', ']', '{', '}', '#']
  ]

  const currentLayout = isNumbers ? numbersLayout : qwertyLayout

  // Determine if key should be uppercase
  const shouldUpperCase = (key: string) => {
    if (isNumbers) return false
    if (isCapsLock && key.match(/[a-z]/)) return true
    if (isShift && key.match(/[a-z]/)) return true
    return false
  }

  return (
    <div className="bg-background border-t-2 border-primary/20 p-4 rounded-t-lg shadow-lg">
      <div className="max-w-4xl mx-auto">
        {/* Keyboard Layout */}
        <div className="space-y-2">
          {currentLayout.map((row, rowIndex) => (
            <div key={rowIndex} className="flex justify-center gap-1">
              {row.map((key) => (
                <button
                  key={key}
                  type="button"
                  onMouseDown={(e) => {
                    // Prevent input blur when clicking keyboard buttons
                    e.preventDefault()
                  }}
                  onClick={() => handleKeyClick(key)}
                  className={`touch-target-md min-w-[3rem] px-3 py-2 rounded-lg font-medium text-lg
                    ${shouldUpperCase(key) ? 'bg-primary text-white' : 'bg-card hover:bg-primary/10 border border-primary/20'}
                    active:scale-95 transition-transform`}
                >
                  {shouldUpperCase(key) ? key.toUpperCase() : key}
                </button>
              ))}
            </div>
          ))}

          {/* Bottom Row - Special Keys */}
          <div className="flex justify-center gap-1 items-center">
            {/* Shift Button */}
            <button
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={handleShiftClick}
              className={`touch-target-md min-w-[4rem] px-3 py-2 rounded-lg font-medium text-lg
                ${isShift && !isCapsLock ? 'bg-primary-dark text-white' : 'bg-card hover:bg-primary/10 border border-primary/20'}
                active:scale-95 transition-transform`}
            >
              ⇧ Shift
            </button>

            {/* Caps Lock Button */}
            <button
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={handleCapsLockClick}
              className={`touch-target-md min-w-[4rem] px-3 py-2 rounded-lg font-medium text-lg
                ${isCapsLock ? 'bg-primary-dark text-white font-bold' : 'bg-card hover:bg-primary/10 border border-primary/20'}
                active:scale-95 transition-transform`}
            >
              ⇪ Caps
            </button>

            {/* Numbers Toggle */}
            <button
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={handleNumbersToggle}
              className={`touch-target-md min-w-[4rem] px-3 py-2 rounded-lg font-medium text-lg
                ${isNumbers ? 'bg-primary text-white' : 'bg-card hover:bg-primary/10 border border-primary/20'}
                active:scale-95 transition-transform`}
            >
              {isNumbers ? 'ABC' : '123'}
            </button>

            {/* Space Button */}
            <button
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => handleKeyClick(' ')}
              className="touch-target-md min-w-[8rem] px-3 py-2 rounded-lg font-medium text-lg bg-card hover:bg-primary/10 border border-primary/20 active:scale-95 transition-transform"
            >
              Space
            </button>

            {/* Clear Button */}
            <button
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={handleClear}
              className="touch-target-md min-w-[4rem] px-3 py-2 rounded-lg font-medium text-lg bg-card hover:bg-red-500/20 border border-red-500/30 text-red-600 active:scale-95 transition-transform"
            >
              Clear
            </button>

            {/* Backspace Button */}
            <button
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={handleBackspace}
              className="touch-target-md min-w-[4rem] px-3 py-2 rounded-lg font-medium text-lg bg-card hover:bg-primary/10 border border-primary/20 active:scale-95 transition-transform"
            >
              ←
            </button>

            {/* Enter Button */}
            <button
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={handleEnter}
              className="touch-target-md min-w-[4rem] px-3 py-2 rounded-lg font-medium text-lg bg-primary text-white hover:bg-primary-dark active:scale-95 transition-transform font-bold"
            >
              Enter
            </button>

            {/* Close Button */}
            {onClose && (
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={onClose}
                className="touch-target-md min-w-[4rem] px-3 py-2 rounded-lg font-medium text-lg bg-card hover:bg-gray-500/20 border border-gray-500/30 active:scale-95 transition-transform"
              >
                ✕
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

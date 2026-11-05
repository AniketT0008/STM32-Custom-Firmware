#include <avr/io.h>
#define F_CPU 16000000UL
#include <util/delay.h>

int main(){
    DDRB |= (1 << DDB5);
    PORTB |= (1 << PORTB5);

    while (1) {
        _delay_ms(1000);
        PORTB &= ~(1 << PORTB5);
        _delay_ms(1000);
        PORTB |= (1 << PORTB5);
    }
}

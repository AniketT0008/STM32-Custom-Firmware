#include <avr/io.h>
#define F_CPU 16000000UL
#include <util/delay.h>

int main(){
    DDRB |= (1 << DDB5);
    PORTB |=(1 << DDB4);

    while(1){
        int x = (PINB & (1 << PINB4));
        x = x >> PINB4;
        if(x == 1){
            PORTB |= (1 << PORTB5);
        }
        else{
            PORTB &= ~(1 << PORTB5);
        }
    }
}

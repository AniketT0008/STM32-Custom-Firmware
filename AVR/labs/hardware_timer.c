#include <avr/io.h>

int main(){
    DDRB |= (1<< DDB5);
    TCCR1B |= (1 << CS12);

    while(1){
        
        if(TCNT1 >= 62500/2){
            PORTB ^= (1 << PORTB5 );
            TCNT1 = 0;
        }
    }
}
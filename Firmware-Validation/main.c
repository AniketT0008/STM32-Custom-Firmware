#include "stm32f446xx.h"

int main(){
    //Setting up the GPIO Pins
    RCC->AHB1ENR |= (1<<0); //Enabling CLock for GPIO
    (void)RCC->AHB1ENR;
    GPIOA->MODER |= (1<<10); //Setting up the direction of the GPIO pin
    GPIOA->MODER &= ~(1<<11); //Setting up the second bit of the direction of GPIO pin

    //Setting up the timer
    RCC->APB1ENR |= RCC_APB1ENR_TIM2EN; //Enables TIM2
    (void)RCC->APB1ENR; // Make it wait a step so it gives it time to enable it
    TIM2->PSC = 15999; //Setting the prescaler value for the HW interupt
    TIM2->ARR = 499; //Setting the overflow limit, how after how many ticks does it overflow
    TIM2->CNT = 0; //setting the starting value of the timer/ticks
    TIM2->EGR = 1;//Resets the timer with current provided setting set to 1 to trigger the event
    TIM2->SR = 0;//Manually Clearing UIF to 0

    //Setting up the UART
    RCC->APB1ENR |= (1 << 17);//Enabling the UART Clock
    (void)RCC->APB1ENR;//Setting up the delay so it give time to enable the UART Clock
    GPIOA->MODER &= ~(1<<4); //setting the mode for t
    GPIOA->MODER |= (1<<5);

    //Setting up PA2, and inside PA2 im setting the value 0111 which corresponds to AFL7 which is USART2_TX
    GPIOA->AFR[0] |= (1<<8);
    GPIOA->AFR[0] |= (1<<9);
    GPIOA->AFR[0] |= (1<<10);
    GPIOA->AFR[0] &= ~(1<<11);

    //Setting up UART Rate baud rate to 115200
    USART2->BRR = 139;

    //Setting up 8N1 Error Protection for data transfer, where 8 bits, N polarity, and 1 start and stop bit
    //they are automatically set but this is good practice
    //To Set 12 Bits you would do USART2->CR1 &=(1<<12);
    USART2->CR1 = 0;//Setting the 8 Bits, no parity
    USART2->CR2 = 0;//Setting the polarity


    //Setting up the interupt
    TIM2->DIER |= (1<<0);//Enabling the interupt, So both UIF, and UIE have to be 1 for the interupt to go on
    NVIC_EnableIRQ(TIM2_IRQn);//Nested Vector Interupt, Sending it to the hardware that manages interupts and priority.
    TIM2->CR1 |= (1<<0);//Starts the timer by enabling CNE(Counter Enable)
    while(1){
    }

}

//Stuff to interupt the CPU with
void TIM2_IRQHandler(void){
    // Your instructions go here
    GPIOA->ODR ^= (1<<5); //setting up the output value of the pin
    TIM2->SR = 0;
}
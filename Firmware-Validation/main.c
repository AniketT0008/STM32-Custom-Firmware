#include "stm32f446xx.h"

#define RX_BUFFER_SIZE 64
#define RX_HIGH_WATERMARK 48
#define RX_LOW_WATERMARK 16

#define TX_BUFFER_SIZE 128
#define MESSAGE_BUFFER_SIZE 128

volatile uint8_t rx_buffer[RX_BUFFER_SIZE];
volatile uint8_t rx_head;
volatile uint8_t rx_tail;
volatile uint32_t rx_overflow_count;

char message_buffer[MESSAGE_BUFFER_SIZE];
uint8_t send_index = 0;
uint8_t message_busy = 0;

volatile uint8_t tx_buffer[TX_BUFFER_SIZE];
volatile uint8_t tx_head;
volatile uint8_t tx_tail;
volatile uint32_t tx_overflow_count;

volatile uint8_t heartbeat_flag = 0; 
volatile uint32_t uart_overrun_count = 0;
volatile uint8_t led_auto = 1;
uint8_t rx_paused = 0;
uint8_t heartbeat_enabled = 1;
uint8_t command_overflow = 0;
uint32_t heartbeat_count = 0;

//Sending one character through PA2
void uart_send_char(char a){
    
    int head = (tx_head + 1) % TX_BUFFER_SIZE;

    while(tx_head == tx_tail){
    }
    USART2->DR = a;
    tx_head = (tx_head + 1) % TX_BUFFER_SIZE;
    USART2 -> CR1 |= (1<<7);
}

void uart_send_string(char a[]){
    
    //Sending one character at a time until I hit '\0'
    for(int i = 0; a[i] != '\0'; i++){
        uart_send_char(a[i]);
    }
}

int str_length(char a[]){
    int count = 0;
    while(1){
        if(a[count] == '\0'){
            return count;
        }
        count++;
    }
}

uint8_t uart_queue_string(char a[]){
    if(message_busy == 1){
        return 0;
    }

    int x = str_length(a);

    if(x>= MESSAGE_BUFFER_SIZE){
        return 0;
    }
    for(int i = 0; i <= x; i++){
        message_buffer[i] = a[i];
    }
    send_index = 0;
    message_busy = 1;
    return 1;
}

void update_tx(){
    if(message_busy == 0){
        return;
    }
    int head = (tx_head+1)%TX_BUFFER_SIZE;
    if(head == tx_tail){
        return;
    }
    tx_buffer[tx_head] = message_buffer[send_index];
    tx_head = head;
    send_index += 1;
    if(message_buffer[send_index] == '\0'){
        message_busy = 0;
        send_index = 0;
    }
    USART2 -> CR1 |= (1<<7);
}

//Counting how many digits are in the number, including 0
int length(uint32_t a){
    if(a == 0){
        return 1;
    }
    int count = 0;
    while(1){
        if(a == 0){
            return count;
        }
        a = a/10;
        count++;
    }
}

uint32_t power(uint32_t base, int exponent){
    uint32_t x = 1; 
    for(int i = 0; i < exponent; i++){
        x *= base;
    }
    return x;
}

int rx_buffer_count(){
    return (rx_head - rx_tail + RX_BUFFER_SIZE) % RX_BUFFER_SIZE;
}

void update_flow_control(void){
    uint8_t x = rx_buffer_count();
    if(x >= RX_HIGH_WATERMARK && rx_paused == 0){
        uart_send_char(0x13); // XOFF
        rx_paused = 1;
    }
    else if(x <= RX_LOW_WATERMARK && rx_paused == 1){
        uart_send_char(0x11); // XON        
        rx_paused = 0;
    }
}

uint8_t string_equal(char a[], char b[]){
    for(int i = 0; a[i] != '\0' || b[i] != '\0'; i++){
        if(a[i] != b[i]){
            return 0;
        }
        else{
        }   
    }
    return 1;
}

void number(uint32_t counter, char d[]){
    int x = length(counter);
    for(int i = 0; i < x; i++){
        //Getting one digit at a time from left to right and adding '0' to get its ASCII character
        d[i] = ((counter / power(10, (x-1)-i)) % 10) + '0';
    }
    //Adding '\0' so uart_send_string knows where to stop
    d[x] = '\0';
}

void uart_send_string_counter(char a[], uint32_t counter){
    char d[12];
    number(counter, d);

    uart_send_string(a);
    uart_send_string(": ");
    uart_send_string(d);
    uart_send_string("\r\n");
}
void normalize_command(char command[]){
    int x = str_length(command);
    int write = 0; 

    for(int i = 0; i < x; i++){
        if(command[i]>= 97 && command[i] <= 122){
            command[i] = command[i] - 32;
        }
        else if(command[i] == 95){
            command[i] = ' ';
        }
    }
    for(int i = 0; i < x; i++){
        if(command[i] == 32 && (command[i] == command[i+1] || write == 0 || command[i+1] == '\0')){
        }
        else{
            command[write] = command[i];
            write++;
        }
    }
    command[write] = '\0';
}

void reset_errors(){
    NVIC_DisableIRQ(USART2_IRQn);
    uart_overrun_count = 0;
    rx_overflow_count = 0;
    NVIC_EnableIRQ(USART2_IRQn);
    uart_send_string("Errors reset successfully\r\n");
}

void send_errors(){
    uart_send_string_counter("UART Overruns", uart_overrun_count);
    uart_send_string_counter("Buffer Overflows", rx_overflow_count);
}

void send_status(){
    uart_send_string("SYSTEM STATUS\r\n");
    if(heartbeat_enabled == 1){
        uart_send_string("Heart Beat: ON\r\n");
    }
    else{
        uart_send_string("Heartbeat: OFF\r\n");
    }
    uart_send_string_counter("Heartbeat", heartbeat_count);
    if(led_auto == 1){
        uart_send_string("LED MODE: AUTO\r\n");
    }
    else{
        uart_send_string("LED MODE: MANUAL\r\n");
    }
    send_errors();
}

void process_command(char command[]){
    normalize_command(command);
    if(string_equal(command, "PING")){
        uart_send_string("PONG\r\n");
    }
    else if(string_equal(command, "LED ON")){
        uart_send_string("LED ON\r\n");
        led_auto = 0;
        GPIOA->ODR |= (1<<5);
    }
    else if(string_equal(command, "LED OFF")){
        uart_send_string("LED OFF\r\n");
        led_auto = 0;
        GPIOA->ODR &= ~(1<<5);
    }
    else if(string_equal(command, "LED AUTO")){
        uart_send_string("LED AUTO\r\n");
        led_auto = 1;
    }
    else if(string_equal(command, "STATUS")){
        uart_send_string("STATUS\r\n");
        send_status();
    }
    else if(string_equal(command, "ERRORS")){
        uart_send_string("ERRORS\r\n");
        send_errors();
    }
    else if(string_equal(command, "RESET ERRORS")){
        reset_errors();
    }
    else if(string_equal(command, "HEARTBEAT ON")){
        uart_send_string("HEARTBEAT ON\r\n");
        heartbeat_enabled = 1;
    }
    else if(string_equal(command, "HEARTBEAT OFF")){
        uart_send_string("HEARTBEAT OFF\r\n");
        heartbeat_enabled = 0;
    }    
    else if(string_equal(command, "RESET COUNT")){
        heartbeat_count = 0;
        uart_send_string("Heartbeat counter reset\r\n");
    }
    else{
        uart_send_string("Unknown command\r\n");
    }
}
//TIM2 interrupts the CPU every 500 ms
void TIM2_IRQHandler(void){
    if(led_auto){
        //Flipping PA5 to turn the LED on or off
        GPIOA->ODR ^= (1<<5);
    }
    //Clearing the timer flags including UIF
    TIM2->SR = 0;
    //Letting main know it's time to send the next heartbeat
    heartbeat_flag = 1;
}

void USART2_IRQHandler(void){
    //Saving SR first since reading DR can clear the flags I'm checking
    uint32_t status = USART2 -> SR; 
    //Checking if I received a character (RXNE, bit 5) or missed one (ORE, bit 3)
    if((((1<<5)&(status)) != 0) || (((1<<3)&(status)) != 0)){
        //Reading DR after SR clears ORE and picks up any waiting byte
        uint8_t data = USART2->DR;
        if(((1<<3)&(status)) != 0){
            //Counting overruns, one overrun can mean I missed multiple characters
            uart_overrun_count++;
        }
        //Only saving the byte if RXNE was set when I read SR
        if(((1<<5)&(status)) != 0 ){
            uint8_t next_head = (rx_head+1) % RX_BUFFER_SIZE;
             if(next_head == rx_tail){
                rx_overflow_count++;
             }
             else{
                rx_buffer[rx_head] = data;
                rx_head = next_head;
             }
        }
    }
    if(((1<<7)&(status)) && ((USART2->CR1)&(1<<7))){
        if(tx_tail != tx_head){
            USART2 -> DR = tx_buffer[tx_tail];
            tx_tail = (tx_tail + 1) % TX_BUFFER_SIZE;
        }
        if(tx_tail == tx_head){
            USART2 -> CR1 &= ~(1<<7);
        }
    }
}

int main(){

    //Enabling the GPIOA clock
    RCC->AHB1ENR |= (1<<0);
    //Reading it back to give the clock time to turn on
    (void)RCC->AHB1ENR;
    //Setting PA3 to alternate function mode (bits 7 and 6 = 10) for RX
    GPIOA->MODER |= (1<<7);
    GPIOA->MODER &= ~(1<<6);

    //Setting PA5 as an output (bits 11 and 10 = 01) for the LED
    GPIOA->MODER |= (1<<10);
    GPIOA->MODER &= ~(1<<11);


    //Enabling the TIM2 clock
    RCC->APB1ENR |= RCC_APB1ENR_TIM2EN;
    (void)RCC->APB1ENR;
    //Dividing 16 MHz by 16000 so the counter goes up once every ms
    TIM2->PSC = 15999;
    //Counting from 0 to 499 so it overflows every 500 ms
    TIM2->ARR = 499;
    TIM2->CNT = 0;
    //Setting UG to load the prescaler and restart the counter
    TIM2->EGR = 1;
    //Clearing UIF so I don't get an interrupt right away from setting UG
    TIM2->SR = 0;


    //Enabling the USART2 clock (bit 17)
    RCC->APB1ENR |= (1<<17);
    (void)RCC->APB1ENR;
    //Setting PA2 to alternate function mode (bits 5 and 4 = 10) for TX
    GPIOA->MODER &= ~(1<<4);
    GPIOA->MODER |= (1<<5);
    //Setting bits 11 to 8 in AFRL to 0111 (AF7) so PA2 sends data through USART2_TX
    GPIOA->AFR[0] |= (1<<8);
    GPIOA->AFR[0] |= (1<<9);
    GPIOA->AFR[0] |= (1<<10);
    GPIOA->AFR[0] &= ~(1<<11);

    //Setting bits 15 to 12 to 0111 (AF7) so PA3 receives data through USART2_RX
    GPIOA->AFR[0] |= (1<<12);
    GPIOA->AFR[0] |= (1<<13);
    GPIOA->AFR[0] |= (1<<14);
    GPIOA->AFR[0] &= ~(1<<15);


    //Setting the baud rate to about 115200 with a 16 MHz APB1 clock (16000000 / 115200 rounds to 139)
    USART2->BRR = 139;


    //Setting up 8 data bits, no parity and 16x oversampling
    USART2->CR1 = 0;
    //Setting up 1 stop bit and leaving the clock output off
    USART2->CR2 = 0;
    //Enabling USART2 (UE, bit 13)
    USART2->CR1 |= (1<<13);
    //Enabling the transmitter (TE, bit 3)
    USART2->CR1 |= (1<<3);
    //Enabling the receiver (RE, bit 2)
    USART2->CR1 |= (1<<2);
    //Letting USART2 request an interrupt for RXNE or ORE (RXNEIE, bit 5)
    USART2->CR1 |= (1<<5);


    //Letting TIM2 request an interrupt when UIF is set (UIE, bit 0)
    TIM2->DIER |= (1<<0);

    //Enabling both interrupts in the NVIC
    NVIC_EnableIRQ(TIM2_IRQn);

    NVIC_EnableIRQ(USART2_IRQn);

    //Starting the timer (CEN, bit 0)
    TIM2->CR1 |= (1<<0);
    uart_send_string("System initialized\r\n");

    char command_buffer[64];
    uint8_t command_index = 0;
    uint8_t command_overflow = 0;

    while(1){
        update_flow_control();
        if(rx_head != rx_tail){
            uint8_t x = rx_buffer[rx_tail];
            rx_tail = (rx_tail + 1) % RX_BUFFER_SIZE;

            if(x == '\r' || x == '\n'){
                if(command_index > 0 && command_overflow == 0){
                    command_buffer[command_index] = '\0';
                    process_command(command_buffer);
                }
                command_index = 0;
                command_overflow = 0;
            }
            else if(command_overflow == 0){
                if(command_index < sizeof(command_buffer) - 1){
                    command_buffer[command_index] = x;
                    command_index++;
                }
                else{
                    command_overflow = 1;
                    uart_send_string("ERROR: Command too long\r\n");
                }
            }
        }
        //Sending the heartbeat here so the timer interrupt doesn't have to wait for UART
        if(heartbeat_flag == 1){
            heartbeat_count += 1;
            heartbeat_flag = 0;
            if(heartbeat_enabled == 1){
                uart_send_string_counter("Heartbeat", heartbeat_count);
            }
        }
    }
}